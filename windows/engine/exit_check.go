package main

import (
	"context"
	"io"
	"net/http"
	"net/netip"
	"strings"
	"time"
)

// Start a second IP service if the first stalls. A fast primary costs one
// request; a slow primary cannot consume the entire carrier's test budget.
func checkExit(client *http.Client, endpoints [2]string, expected string, timeout time.Duration) bool {
	ctx, cancel := context.WithTimeout(context.Background(), timeout)
	defer cancel()
	results := make(chan string, 2)
	lookup := func(url string) {
		address := ""
		defer func() { results <- address }()
		req, err := http.NewRequestWithContext(ctx, http.MethodGet, url, nil)
		if err != nil {
			return
		}
		resp, err := client.Do(req)
		if err != nil {
			return
		}
		defer resp.Body.Close()
		if resp.StatusCode != http.StatusOK {
			return
		}
		body, err := io.ReadAll(io.LimitReader(resp.Body, 2049))
		if err != nil || len(body) > 2048 {
			return
		}
		for _, line := range strings.Split(strings.TrimSpace(string(body)), "\n") {
			value := strings.TrimSpace(strings.TrimPrefix(line, "ip="))
			if ip, err := netip.ParseAddr(value); err == nil {
				address = ip.String()
				return
			}
		}
	}
	go lookup(endpoints[0])
	timer := time.NewTimer(min(timeout/3, time.Second))
	defer timer.Stop()
	select {
	case address := <-results:
		if address != "" {
			return address == expected
		}
		go lookup(endpoints[1])
		select {
		case address = <-results:
			return address == expected
		case <-ctx.Done():
			return false
		}
	case <-ctx.Done():
		return false
	case <-timer.C:
		go lookup(endpoints[1])
	}
	for i := 0; i < 2; i++ {
		select {
		case address := <-results:
			if address != "" {
				return address == expected
			}
		case <-ctx.Done():
			return false
		}
	}
	return false
}
