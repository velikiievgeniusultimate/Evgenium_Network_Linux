package main

import "testing"

func TestSelectPhysicalIndexPrefersLowestMetricPhysicalAdapter(t *testing.T) {
	adapters := []adapterCandidate{
		{Index: 12, Luid: 100, Alias: "EvgeniumTunnel", IfType: 53, OperUp: true, Metric: 0},
		{Index: 5, Luid: 200, Alias: "Wi-Fi", IfType: 71, OperUp: true, Metric: 25},
		{Index: 3, Luid: 300, Alias: "Ethernet", IfType: 6, OperUp: true, Metric: 10},
	}
	routes := []routeCandidate{
		{IfIndex: 12, IfLuid: 100, DestIPv4: [4]byte{0, 0, 0, 0}, PrefixLen: 0, HasNextHop: false, Metric: 0},
		{IfIndex: 5, IfLuid: 200, DestIPv4: [4]byte{0, 0, 0, 0}, PrefixLen: 0, HasNextHop: true, Metric: 0},
		{IfIndex: 3, IfLuid: 300, DestIPv4: [4]byte{0, 0, 0, 0}, PrefixLen: 0, HasNextHop: true, Metric: 5},
	}
	idx, err := selectPhysicalIndex(routes, adapters, 100)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if idx != 3 {
		t.Fatalf("expected Ethernet index 3 (metric 15), got %d", idx)
	}
}

func TestSelectPhysicalIndexExcludesTunnelByLuidAndAlias(t *testing.T) {
	adapters := []adapterCandidate{
		{Index: 9, Luid: 900, Alias: "CustomAlias", IfType: 53, OperUp: true, Metric: 0},
		{Index: 10, Luid: 901, Alias: "evgeniumtunnel", IfType: 6, OperUp: true, Metric: 0},
		{Index: 7, Luid: 700, Alias: "Ethernet", IfType: 6, OperUp: true, Metric: 30},
	}
	routes := []routeCandidate{
		{IfIndex: 9, IfLuid: 900, PrefixLen: 0, HasNextHop: true, Metric: 0},
		{IfIndex: 10, IfLuid: 901, PrefixLen: 0, HasNextHop: true, Metric: 0},
		{IfIndex: 7, IfLuid: 700, PrefixLen: 0, HasNextHop: true, Metric: 5},
	}
	idx, err := selectPhysicalIndex(routes, adapters, 900)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if idx != 7 {
		t.Fatalf("expected physical index 7, got %d", idx)
	}
}

func TestSelectPhysicalIndexSupportsPPPoEOnLinkAndIgnoresLoopbackTunnelDown(t *testing.T) {
	adapters := []adapterCandidate{
		{Index: 1, Luid: 10, Alias: "Loopback", IfType: ifTypeSoftwareLoopback, OperUp: true, Metric: 0},
		{Index: 2, Luid: 20, Alias: "Teredo", IfType: ifTypeTunnel, OperUp: true, Metric: 0},
		{Index: 4, Luid: 40, Alias: "OfflineNIC", IfType: 6, OperUp: false, Metric: 1},
		{Index: 8, Luid: 80, Alias: "PPPoE", IfType: 23, OperUp: true, Metric: 20},
	}
	routes := []routeCandidate{
		{IfIndex: 1, IfLuid: 10, PrefixLen: 0, HasNextHop: false, Metric: 0, Loopback: true},
		{IfIndex: 2, IfLuid: 20, PrefixLen: 0, HasNextHop: false, Metric: 0},
		{IfIndex: 4, IfLuid: 40, PrefixLen: 0, HasNextHop: true, Metric: 0},
		{IfIndex: 8, IfLuid: 80, PrefixLen: 0, HasNextHop: false, Metric: 5},
	}
	idx, err := selectPhysicalIndex(routes, adapters, 0)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if idx != 8 {
		t.Fatalf("expected PPPoE index 8, got %d", idx)
	}
}

func TestSelectPhysicalIndexAvoidsUint32MetricOverflow(t *testing.T) {
	adapters := []adapterCandidate{
		{Index: 2, Luid: 20, Alias: "BrokenMetricNIC", IfType: 6, OperUp: true, Metric: 10},
		{Index: 6, Luid: 60, Alias: "Ethernet", IfType: 6, OperUp: true, Metric: 20},
	}
	routes := []routeCandidate{
		{IfIndex: 2, IfLuid: 20, PrefixLen: 0, HasNextHop: true, Metric: 0xffffffff},
		{IfIndex: 6, IfLuid: 60, PrefixLen: 0, HasNextHop: true, Metric: 5},
	}
	idx, err := selectPhysicalIndex(routes, adapters, 0)
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if idx != 6 {
		t.Fatalf("expected index 6 (metric 25) over overflowed metric, got %d", idx)
	}
}

func TestSelectPhysicalIndexTieBreaksNextHopThenIndexAndFailsOffline(t *testing.T) {
	adapters := []adapterCandidate{
		{Index: 9, Luid: 90, Alias: "NIC-A", IfType: 6, OperUp: true, Metric: 10},
		{Index: 4, Luid: 40, Alias: "NIC-B", IfType: 6, OperUp: true, Metric: 10},
	}
	routes := []routeCandidate{
		{IfIndex: 4, IfLuid: 40, PrefixLen: 0, HasNextHop: false, Metric: 5},
		{IfIndex: 9, IfLuid: 90, PrefixLen: 0, HasNextHop: true, Metric: 5},
	}
	idx, err := selectPhysicalIndex(routes, adapters, 0)
	if err != nil || idx != 9 {
		t.Fatalf("expected tie-breaker to pick HasNextHop index 9, got %d (err=%v)", idx, err)
	}

	if _, err := selectPhysicalIndex(nil, adapters, 0); err == nil || err.Error() != "physical_route_missing" {
		t.Fatalf("expected physical_route_missing on empty table, got %v", err)
	}
}
