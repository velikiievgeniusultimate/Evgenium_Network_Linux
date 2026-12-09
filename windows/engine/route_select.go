package main

import (
	"errors"
	"strings"
)

const (
	ifTypeSoftwareLoopback = 24
	ifTypeTunnel           = 131
)

type routeCandidate struct {
	IfIndex    uint32
	IfLuid     uint64
	DestIPv4   [4]byte
	PrefixLen  uint8
	HasNextHop bool
	Metric     uint32
	Loopback   bool
}

type adapterCandidate struct {
	Index  uint32
	Luid   uint64
	Alias  string
	IfType uint32
	OperUp bool
	Metric uint32
}

func selectPhysicalIndex(routes []routeCandidate, adapters []adapterCandidate, excludedLuid uint64) (uint32, error) {
	byIndex := make(map[uint32]adapterCandidate, len(adapters))
	byLuid := make(map[uint64]adapterCandidate, len(adapters))
	for _, a := range adapters {
		if a.Index != 0 {
			byIndex[a.Index] = a
		}
		if a.Luid != 0 {
			byLuid[a.Luid] = a
		}
	}

	found := false
	bestIndex := uint32(0)
	bestMetric := uint64(0)
	bestHasNextHop := false

	for _, r := range routes {
		if r.PrefixLen != 0 || r.DestIPv4 != [4]byte{0, 0, 0, 0} || r.Loopback || r.IfIndex == 0 {
			continue
		}
		if excludedLuid != 0 && r.IfLuid == excludedLuid {
			continue
		}
		a, ok := byIndex[r.IfIndex]
		if !ok && r.IfLuid != 0 {
			a, ok = byLuid[r.IfLuid]
		}
		if !ok || !a.OperUp {
			continue
		}
		if excludedLuid != 0 && a.Luid == excludedLuid {
			continue
		}
		if strings.EqualFold(strings.TrimSpace(a.Alias), "EvgeniumTunnel") {
			continue
		}
		if a.IfType == ifTypeSoftwareLoopback || a.IfType == ifTypeTunnel {
			continue
		}
		totalMetric := uint64(r.Metric) + uint64(a.Metric)
		if !found ||
			totalMetric < bestMetric ||
			(totalMetric == bestMetric && r.HasNextHop && !bestHasNextHop) ||
			(totalMetric == bestMetric && r.HasNextHop == bestHasNextHop && r.IfIndex < bestIndex) {
			found = true
			bestIndex = r.IfIndex
			bestMetric = totalMetric
			bestHasNextHop = r.HasNextHop
		}
	}

	if !found || bestIndex == 0 {
		return 0, errors.New("physical_route_missing")
	}
	return bestIndex, nil
}
