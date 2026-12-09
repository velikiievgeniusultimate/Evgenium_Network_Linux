package main

import (
	"encoding/binary"
	"errors"
	"fmt"
	"golang.org/x/sys/windows"
	"io"
	"math/bits"
	"net"
	"net/netip"
	"strings"
	"sync"
	"syscall"
	"time"
	"unsafe"
)

// One authenticated WG session survives carrier changes. All carriers return
// packets to the same local UDP association; no parallel WG identities can race.
type carrier struct {
	tcp    net.Conn
	udp    *net.UDPConn
	remote *net.UDPAddr
	direct bool
}
type packetBridge struct {
	mu          sync.Mutex
	listener    net.Listener
	udp         *net.UDPConn
	direct      *net.UDPConn
	peers       map[string]*carrier
	current     string
	client      *net.UDPAddr
	association net.Conn
	closed      bool
}

var (
	iphlpapi               = windows.NewLazySystemDLL("iphlpapi.dll")
	procGetIpForwardTable2 = iphlpapi.NewProc("GetIpForwardTable2")
	procFreeMibTable       = iphlpapi.NewProc("FreeMibTable")
)

type rawSockaddrInet struct {
	Family uint16
	Data   [26]byte
}

type ipAddressPrefix struct {
	Prefix       rawSockaddrInet
	PrefixLength uint8
	_            [3]byte
}

type mibIpForwardRow2 struct {
	InterfaceLuid        uint64
	InterfaceIndex       uint32
	DestinationPrefix    ipAddressPrefix
	NextHop              rawSockaddrInet
	SitePrefixLength     uint8
	_                    [3]byte
	ValidLifetime        uint32
	PreferredLifetime    uint32
	Metric               uint32
	Protocol             uint32
	Loopback             uint8
	AutoconfigureAddress uint8
	Publish              uint8
	Immortal             uint8
	Age                  uint32
	Origin               uint32
}

type mibIpForwardTable2 struct {
	NumEntries uint32
	_          uint32
	Table      [1]mibIpForwardRow2
}

func listAdapters() ([]adapterCandidate, error) {
	const flags = windows.GAA_FLAG_SKIP_ANYCAST | windows.GAA_FLAG_SKIP_MULTICAST | windows.GAA_FLAG_SKIP_DNS_SERVER
	size := uint32(16 * 1024)
	for attempt := 0; attempt < 5; attempt++ {
		buf := make([]byte, size)
		aa := (*windows.IpAdapterAddresses)(unsafe.Pointer(&buf[0]))
		err := windows.GetAdaptersAddresses(windows.AF_INET, flags, 0, aa, &size)
		if err == nil {
			adapters := []adapterCandidate{}
			for cur := aa; cur != nil; cur = cur.Next {
				adapters = append(adapters, adapterCandidate{
					Index:  cur.IfIndex,
					Luid:   cur.Luid,
					Alias:  windows.UTF16PtrToString(cur.FriendlyName),
					IfType: cur.IfType,
					OperUp: cur.OperStatus == windows.IfOperStatusUp,
					Metric: cur.Ipv4Metric,
				})
			}
			return adapters, nil
		}
		if !errors.Is(err, windows.ERROR_BUFFER_OVERFLOW) || size == 0 {
			return nil, fmt.Errorf("physical_adapters: %w", err)
		}
	}
	return nil, errors.New("physical_adapters_overflow")
}

// Query the original default routes via Win32 IP Helper API, explicitly excluding our TUN.
// A best-route lookup after activation would select the TUN again and recursively eat WG.
func physicalIndex() (uint32, error) {
	var table *mibIpForwardTable2
	r, _, _ := procGetIpForwardTable2.Call(uintptr(windows.AF_INET), uintptr(unsafe.Pointer(&table)))
	if r != 0 {
		return 0, fmt.Errorf("physical_route: %w", windows.Errno(r))
	}
	if table == nil {
		return 0, errors.New("physical_route_missing")
	}
	defer procFreeMibTable.Call(uintptr(unsafe.Pointer(table)))
	if table.NumEntries == 0 {
		return 0, errors.New("physical_route_missing")
	}
	rows := unsafe.Slice(&table.Table[0], table.NumEntries)
	routes := make([]routeCandidate, 0, len(rows))
	for _, row := range rows {
		var dest [4]byte
		if row.DestinationPrefix.Prefix.Family == windows.AF_INET {
			copy(dest[:], row.DestinationPrefix.Prefix.Data[2:6])
		}
		var nextHop [4]byte
		hasNextHop := false
		if row.NextHop.Family == windows.AF_INET {
			copy(nextHop[:], row.NextHop.Data[2:6])
			hasNextHop = nextHop != [4]byte{}
		}
		routes = append(routes, routeCandidate{
			IfIndex:    row.InterfaceIndex,
			IfLuid:     row.InterfaceLuid,
			DestIPv4:   dest,
			PrefixLen:  row.DestinationPrefix.PrefixLength,
			HasNextHop: hasNextHop,
			Metric:     row.Metric,
			Loopback:   row.Loopback != 0,
		})
	}
	adapters, err := listAdapters()
	if err != nil {
		return 0, err
	}
	excludedLuid, _ := tunnelLUID()
	return selectPhysicalIndex(routes, adapters, excludedLuid)
}
func nativeUDP() (*net.UDPConn, error) {
	index, e := physicalIndex()
	if e != nil {
		return nil, e
	}
	d := net.Dialer{Timeout: 3 * time.Second, Control: func(_, _ string, raw syscall.RawConn) error {
		var result error
		e := raw.Control(func(fd uintptr) {
			result = windows.SetsockoptInt(windows.Handle(fd), windows.IPPROTO_IP, 31, int(bits.ReverseBytes32(index)))
		})
		if e != nil {
			return e
		}
		return result
	}}
	conn, e := d.Dial("udp4", "195.209.211.163:51820")
	if e != nil {
		return nil, e
	}
	return conn.(*net.UDPConn), nil
}
func newPacketBridge() (*packetBridge, error) {
	listener, e := net.Listen("tcp4", "127.0.0.1:18560")
	if e != nil {
		return nil, e
	}
	udp, e := net.ListenUDP("udp4", &net.UDPAddr{IP: net.IPv4(127, 0, 0, 1), Port: 18560})
	if e != nil {
		listener.Close()
		return nil, e
	}
	b := &packetBridge{listener: listener, udp: udp, peers: map[string]*carrier{}, current: "ru-wg"}
	go b.accept()
	go b.receive()
	return b, nil
}
func (b *packetBridge) accept() {
	for {
		conn, e := b.listener.Accept()
		if e != nil {
			return
		}
		go b.associate(conn)
	}
}
func (b *packetBridge) associate(conn net.Conn) {
	defer conn.Close()
	conn.SetDeadline(time.Now().Add(3 * time.Second))
	header := make([]byte, 2)
	if _, e := io.ReadFull(conn, header); e != nil || header[0] != 5 || header[1] < 1 {
		return
	}
	methods := make([]byte, int(header[1]))
	if _, e := io.ReadFull(conn, methods); e != nil {
		return
	}
	allowed := false
	for _, m := range methods {
		allowed = allowed || m == 0
	}
	if !allowed {
		return
	}
	conn.Write([]byte{5, 0})
	request := make([]byte, 4)
	if _, e := io.ReadFull(conn, request); e != nil || request[0] != 5 || request[1] != 3 {
		return
	}
	n := 4
	if request[3] == 4 {
		n = 16
	} else if request[3] != 1 {
		return
	}
	address := make([]byte, n+2)
	if _, e := io.ReadFull(conn, address); e != nil {
		return
	}
	// Publish the association before acknowledging it. The client can send its
	// first WG handshake on another CPU as soon as it receives the reply.
	b.mu.Lock()
	old := b.association
	b.association = conn
	b.client = nil
	b.mu.Unlock()
	if old != nil {
		old.Close()
	}
	conn.Write([]byte{5, 0, 0, 1, 127, 0, 0, 1, 0x48, 0x80})
	conn.SetDeadline(time.Time{})
	io.Copy(io.Discard, conn)
	b.mu.Lock()
	if b.association == conn {
		b.association = nil
		b.client = nil
	}
	b.mu.Unlock()
}
func (b *packetBridge) route(id string) error {
	b.mu.Lock()
	defer b.mu.Unlock()
	if b.closed {
		return errors.New("bridge_closed")
	}
	known := false
	for _, t := range transports {
		known = known || t.ID == id
	}
	if !known {
		return errors.New("unknown_carrier")
	}
	b.current = id
	return nil
}
func (b *packetBridge) currentRoute() string { b.mu.Lock(); defer b.mu.Unlock(); return b.current }
func (b *packetBridge) getCarrier(id string) (*carrier, error) {
	b.mu.Lock()
	defer b.mu.Unlock()
	if b.closed {
		return nil, net.ErrClosed
	}
	if c := b.peers[id]; c != nil {
		return c, nil
	}
	var c *carrier
	var e error
	if id == "ru-wg" {
		udp, err := nativeUDP()
		e = err
		if e == nil {
			c = &carrier{udp: udp, direct: true}
		}
	} else {
		index := -1
		for i, t := range transports {
			if t.ID == id {
				index = i
			}
		}
		if index < 0 {
			return nil, errors.New("unknown_carrier")
		}
		tcp, udp, remote, err := udpRelay(18570 + index)
		e = err
		if e == nil {
			c = &carrier{tcp: tcp, udp: udp, remote: remote}
		}
	}
	if e != nil {
		return nil, e
	}
	b.peers[id] = c
	go b.responses(id, c)
	if c.tcp != nil {
		// The lifetime of a SOCKS UDP association is the control TCP connection.
		// An idle UDP socket alone does not report that its relay was destroyed.
		go func() {
			_, _ = io.Copy(io.Discard, c.tcp)
			b.drop(id, c)
		}()
	}
	return c, nil
}
func (b *packetBridge) receive() {
	buffer := make([]byte, 8192)
	for {
		n, peer, e := b.udp.ReadFromUDP(buffer)
		if e != nil {
			return
		}
		if n < 10 || buffer[0] != 0 || buffer[1] != 0 || buffer[2] != 0 || buffer[3] != 1 || string(buffer[4:8]) != string([]byte{195, 209, 211, 163}) || binary.BigEndian.Uint16(buffer[8:10]) != 51820 || n-10 > 4096 {
			continue
		}
		b.mu.Lock()
		if b.association == nil {
			b.mu.Unlock()
			continue
		}
		b.client = peer
		id := b.current
		b.mu.Unlock()
		c, e := b.getCarrier(id)
		if e != nil {
			continue
		}
		if c.direct {
			_, e = c.udp.Write(buffer[10:n])
		} else {
			packet := append([]byte{0, 0, 0, 1, 127, 0, 0, 1, 0xca, 0x6c}, buffer[10:n]...)
			_, e = c.udp.WriteToUDP(packet, c.remote)
		}
		if e != nil {
			b.drop(id, c)
		}
	}
}
func (b *packetBridge) responses(id string, c *carrier) {
	buffer := make([]byte, 8192)
	for {
		n, e := c.udp.Read(buffer)
		if e != nil {
			b.drop(id, c)
			return
		}
		payload := buffer[:n]
		if !c.direct {
			if n < 10 || buffer[2] != 0 {
				continue
			}
			offset := 10
			if buffer[3] == 4 {
				offset = 22
			}
			if n < offset {
				continue
			}
			payload = buffer[offset:n]
		}
		if len(payload) > 4096 {
			continue
		}
		b.mu.Lock()
		peer := b.client
		closed := b.closed
		b.mu.Unlock()
		if peer != nil && !closed {
			packet := append([]byte{0, 0, 0, 1, 195, 209, 211, 163, 0xca, 0x6c}, payload...)
			b.udp.WriteToUDP(packet, peer)
		}
	}
}
func (b *packetBridge) drop(id string, c *carrier) {
	b.mu.Lock()
	if b.peers[id] == c {
		delete(b.peers, id)
		c.udp.Close()
		if c.tcp != nil {
			c.tcp.Close()
		}
	}
	b.mu.Unlock()
}
func (b *packetBridge) close() {
	b.mu.Lock()
	if b.closed {
		b.mu.Unlock()
		return
	}
	b.closed = true
	for _, c := range b.peers {
		c.udp.Close()
		if c.tcp != nil {
			c.tcp.Close()
		}
	}
	if b.association != nil {
		b.association.Close()
	}
	b.mu.Unlock()
	b.listener.Close()
	b.udp.Close()
}
func (b *packetBridge) resetCarrier(id string) {
	b.mu.Lock()
	c := b.peers[id]
	b.mu.Unlock()
	if c != nil {
		b.drop(id, c)
	}
}
func loopbackName() string {
	interfaces, _ := net.Interfaces()
	for _, inf := range interfaces {
		if inf.Flags&net.FlagLoopback != 0 {
			return inf.Name
		}
	}
	return "Loopback Pseudo-Interface 1"
}

func physicalLAN() ([]string, error) {
	index, e := physicalIndex()
	if e != nil {
		return nil, e
	}
	inf, e := net.InterfaceByIndex(int(index))
	if e != nil {
		return nil, e
	}
	addresses, e := inf.Addrs()
	if e != nil {
		return nil, e
	}
	result := []string{}
	for _, a := range addresses {
		p, e := netip.ParsePrefix(a.String())
		if e != nil || !p.Addr().Is4() || p.Bits() == 0 || p.Addr().IsLoopback() || p.Addr().IsLinkLocalUnicast() {
			continue
		}
		if overlapsReservedVPN(p) {
			continue
		}
		result = append(result, p.Masked().String())
	}
	return canonicalLAN(result), nil
}

func (b *packetBridge) resetAllCarriers() {
	b.mu.Lock()
	old := b.peers
	b.peers = map[string]*carrier{}
	b.mu.Unlock()
	for _, c := range old {
		c.udp.Close()
		if c.tcp != nil {
			c.tcp.Close()
		}
	}
}
