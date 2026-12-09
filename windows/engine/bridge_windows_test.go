//go:build windows

package main

import (
	"testing"
	"unsafe"
)

func TestMibIpForwardRow2Layout(t *testing.T) {
	if got := unsafe.Sizeof(mibIpForwardRow2{}); got != 104 {
		t.Fatalf("sizeof(mibIpForwardRow2) = %d, want 104", got)
	}
	var row mibIpForwardRow2
	if got := unsafe.Offsetof(row.DestinationPrefix); got != 12 {
		t.Fatalf("offsetof(DestinationPrefix) = %d, want 12", got)
	}
	if got := unsafe.Offsetof(row.NextHop); got != 44 {
		t.Fatalf("offsetof(NextHop) = %d, want 44", got)
	}
	if got := unsafe.Offsetof(row.Metric); got != 84 {
		t.Fatalf("offsetof(Metric) = %d, want 84", got)
	}
	if got := unsafe.Offsetof(row.Loopback); got != 92 {
		t.Fatalf("offsetof(Loopback) = %d, want 92", got)
	}
	var table mibIpForwardTable2
	if got := unsafe.Offsetof(table.Table); got != 8 {
		t.Fatalf("offsetof(Table) = %d, want 8", got)
	}
}

func TestPhysicalIndexAndLANOnWindows(t *testing.T) {
	index, err := physicalIndex()
	if err != nil {
		t.Fatalf("physicalIndex() failed: %v", err)
	}
	if index == 0 {
		t.Fatal("physicalIndex() returned 0")
	}
	lan, err := physicalLAN()
	if err != nil {
		t.Fatalf("physicalLAN() failed: %v", err)
	}
	for _, prefix := range lan {
		if prefix == "10.78.0.0/16" || prefix == "198.18.254.0/30" {
			t.Fatalf("reserved VPN prefix leaked into physicalLAN: %s", prefix)
		}
	}
}
