package main

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net"
	"os"
	"path/filepath"
	"sort"
	"sync"
	"time"

	"golang.org/x/sys/windows"
)

var diagnosticWork sync.Mutex

type engineObservation struct {
	LastExitCode  *uint32 `json:"last_exit_code,omitempty"`
	Outcome       string  `json:"outcome"`
	Phase         string  `json:"phase"`
	ServicesRoute string  `json:"services_route,omitempty"`
	Recovery      string  `json:"recovery,omitempty"`
	Restarts      int     `json:"restarts"`
}
type carrierReport struct {
	Routes    []Rank                   `json:"routes"`
	Transfers []TransferProbe          `json:"transfers"`
	Packets   map[string][]PacketProbe `json:"packets"`
	Services  []ServiceProbe           `json:"services"`
	Engine    engineObservation        `json:"engine"`
}

func localSOCKS(port int) string {
	conn, err := net.DialTimeout("tcp4", fmt.Sprintf("127.0.0.1:%d", port), time.Second)
	if err == nil {
		defer conn.Close()
		conn.SetDeadline(time.Now().Add(time.Second))
		var greeting [2]byte
		if _, err = conn.Write([]byte{5, 1, 0}); err == nil {
			if _, err = io.ReadFull(conn, greeting[:]); err == nil {
				if greeting == [2]byte{5, 0} {
					return "ok"
				}
				return "local_protocol"
			}
		}
	}
	var timeout net.Error
	switch {
	case errors.Is(err, windows.WSAECONNREFUSED):
		return "local_refused"
	case errors.Is(err, windows.WSAEACCES):
		return "local_denied"
	case errors.As(err, &timeout) && timeout.Timeout():
		return "local_timeout"
	default:
		return "local_unavailable"
	}
}

// A local failure terminates the sweep and releases the watchdog immediately.
// Checking public websites against a missing SOCKS listener measures nothing.
func (r *carrierReport) ready(port int, phase string) bool {
	r.Engine.Phase = phase
	r.Engine.Outcome = localSOCKS(port)
	return r.Engine.Outcome == "ok"
}
func (r *carrierReport) measure(ctx context.Context, t Transport) bool {
	for !bridgeWork.TryLock() {
		select {
		case <-ctx.Done():
			r.Engine.Outcome = "busy"
			r.Engine.Phase = "waiting"
			return false
		case <-time.After(100 * time.Millisecond):
		}
	}
	defer bridgeWork.Unlock()
	if ctx.Err() != nil {
		r.Engine.Outcome = "busy"
		r.Engine.Phase = "waiting"
		return false
	}
	port := routePort(t.ID)
	if !r.ready(port, "before_route") {
		return false
	}
	old := currentBridge.currentRoute()
	defer currentBridge.route(old)
	if err := currentBridge.route(t.ID); err != nil {
		r.Engine.Outcome = "local_unavailable"
		return false
	}
	rank := probe(t)
	if !r.ready(port, "after_route") {
		return false
	}
	r.Routes = append(r.Routes, rank)
	if !rank.Good {
		return true
	}
	// Capture the service results through a verified route. Prefer the
	// current route, which is first in the sweep; record which route was used.
	if r.Engine.ServicesRoute == "" {
		r.Services = serviceProbes(port)
		r.Engine.ServicesRoute = t.ID
		if !r.ready(port, "services") {
			return false
		}
	}
	r.Transfers = append(r.Transfers, uploadProbe(t.ID))
	if !r.ready(port, "upload") {
		return false
	}
	r.Packets[t.ID] = udpPackets(port)
	return r.ready(port, "udp")
}

func diagnoseCarriers(ctx context.Context, sid string) carrierReport {
	ctx, cancel := context.WithTimeout(ctx, 135*time.Second)
	defer cancel()
	r := carrierReport{Routes: []Rank{}, Transfers: []TransferProbe{}, Packets: map[string][]PacketProbe{}, Services: []ServiceProbe{}}
	order := append([]Transport(nil), transports...)
	current := currentBridge.currentRoute()
	sort.SliceStable(order, func(i, j int) bool { return order[i].ID == current && order[j].ID != current })
	for _, t := range order {
		if !r.measure(ctx, t) {
			break
		}
	}
	if r.Engine.Outcome == "ok" {
		r.Engine.Phase = "done"
		if r.Engine.ServicesRoute == "" {
			r.Engine.Outcome = "no_verified_exit"
		}
	}
	sort.SliceStable(r.Routes, func(i, j int) bool {
		if r.Routes[i].Good != r.Routes[j].Good {
			return r.Routes[i].Good
		}
		return r.Routes[i].Mbps > r.Routes[j].Mbps
	})
	var st Status
	if data, err := os.ReadFile(filepath.Join(dataDir(sid), "status.json")); err == nil && json.Unmarshal(data, &st) == nil {
		r.Engine.LastExitCode = st.LastExitCode
		r.Engine.Recovery = st.RecoveryReason
		r.Engine.Restarts = st.Restarts
	}
	return r
}
