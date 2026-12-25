package main

import "time"

type Rank struct {
	ID    string  `json:"id"`
	Label string  `json:"label"`
	Mbps  float64 `json:"download_mbps"`
	RTT   int64   `json:"rtt_ms"`
	Good  bool    `json:"good"`
	Error string  `json:"error,omitempty"`
}

// The saved measurement order never changes when a route fails.
func rankingCurrent(ranks []Rank) bool {
	if len(ranks) != len(transports) {
		return false
	}
	seen := map[string]bool{}
	for _, r := range ranks {
		if seen[r.ID] {
			return false
		}
		seen[r.ID] = true
	}
	for _, t := range transports {
		if !seen[t.ID] {
			return false
		}
	}
	return true
}

func choose(c Config, ranks []Rank) string {
	if c.Policy.Route != "" && c.Policy.Route != "auto" {
		return c.Policy.Route
	}
	if len(ranks) == 0 {
		return ""
	}
	return ranks[0].ID
}

func following(c Config, ranks []Rank, current string) string {
	if c.Policy.Route != "" && c.Policy.Route != "auto" {
		return c.Policy.Route
	}
	position := -1
	for i, r := range ranks {
		if r.ID == current {
			position = i
		}
	}
	if len(ranks) == 0 {
		return ""
	}
	return ranks[(position+1)%len(ranks)].ID
}

// A fixed route gets one renewed association before a core rebuild. In auto
// mode each saved carrier gets a turn, even on a network with native UDP down.
func rebuildAfterCarriers(mode string, count, attempts int, last, now time.Time) bool {
	if mode != "" && mode != "auto" {
		count = 1
	}
	return attempts >= max(2, count) && (last.IsZero() || now.Sub(last) >= time.Minute)
}

// Keep a generous cold-start budget. After a successful connection the
// last verified HTTPS round trip gives us a bound for detecting a silent
// carrier. Reopen the budget after a full pass or on a slow network.
func verificationBudget(lastRTT time.Duration, changes, count int) time.Duration {
	const full = 7 * time.Second
	if lastRTT <= 0 || changes >= max(2, count) {
		return full
	}
	return min(full, max(2500*time.Millisecond, 4*lastRTT))
}

func nextHealthCheck(failures int) time.Duration {
	if failures > 0 {
		return 250 * time.Millisecond
	}
	return 5 * time.Second
}
