package main

import (
	"io"
	"net"
	"testing"
)

func TestDiagnosticStopsAtInvalidLocalListener(t *testing.T) {
	listener, err := net.Listen("tcp4", "127.0.0.1:0")
	if err != nil {
		t.Fatal(err)
	}
	defer listener.Close()
	go func() {
		conn, e := listener.Accept()
		if e != nil {
			return
		}
		defer conn.Close()
		var greeting [3]byte
		if _, e = io.ReadFull(conn, greeting[:]); e == nil {
			conn.Write([]byte{5, 255})
		}
	}()
	var r carrierReport
	if r.ready(listener.Addr().(*net.TCPAddr).Port, "upload") || r.Engine.Outcome != "local_protocol" || r.Engine.Phase != "upload" {
		t.Fatal("local failure not identified", r.Engine)
	}
}
