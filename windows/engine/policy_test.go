package main

import (
	"encoding/json"
	"strings"
	"testing"
)

func fixture() Config {
	return Config{Schema: 1, Owner: "S-1-5-21-1-2-3-1001", PrivateKey: "AQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQE=", Profile: Profile{Schema: 1, PublicKey: "AgICAgICAgICAgICAgICAgICAgICAgICAgICAgICAgI=", Endpoint: "195.209.211.163:51820", Address: "10.78.0.2/32", MTU: 1280}, Policy: Policy{Route: "auto"}, LAN: []string{"192.168.0.0/24"}}
}
func TestRejectInjectedPolicy(t *testing.T) {
	for cat, values := range map[string][]string{"applications": {"cmd.exe\nanything", "../bad", "evil.exe;calc"}, "networks": {"https://site.com/x", "0.0.0.0/0", "10.78.0.2", "198.18.254.0/24", "bad..com"}, "ports": {"tcp:0:out", "udp:53:both", "tcp:65536:out", "udp:12:weird"}, "dns": {"127.0.0.1", "0.0.0.0", "1.1.1.1;calc"}} {
		for _, v := range values {
			if validateException(cat, v) == nil {
				t.Errorf("accepted %s %q", cat, v)
			}
		}
	}
}
func TestPolicyAndDNSIsolation(t *testing.T) {
	c := fixture()
	c.Policy.Applications = []string{`C:\Apps\client.exe`}
	c.Policy.Networks = []string{"example.com", "=exact.example.com", "203.0.113.9"}
	c.Policy.Ports = []string{"tcp:443:out", "udp:25565:in"}
	c.Policy.DNS = []string{"192.168.0.1"}
	b, e := marshalCore(c, "ru-wg", false)
	if e != nil {
		t.Fatal(e)
	}
	s := string(b)
	if !strings.Contains(s, "autoSystemRoutingTable") || strings.Contains(s, "Waydroid") {
		t.Fatal("wrong platform")
	}
	var v map[string]any
	json.Unmarshal(b, &v)
	rules := v["routing"].(map[string]any)["rules"].([]any)
	dnsAt, appAt := -1, -1
	for i, r := range rules {
		rule := r.(map[string]any)
		if rule["outboundTag"] == "dns-out" {
			dnsAt = i
		}
		if _, ok := rule["process"]; ok {
			appAt = i
		}
	}
	if dnsAt < 0 || appAt <= dnsAt {
		t.Fatal("application can bypass DNS isolation")
	}
	last := rules[len(rules)-1].(map[string]any)
	if last["outboundTag"] != "vpn" {
		t.Fatal("unmatched traffic can bypass VPN")
	}
}

func TestDirectApplicationFolder(t *testing.T) {
	folder := `C:\Games\CLBB\`
	if err := validateException("applications", folder); err != nil {
		t.Fatal(err)
	}
	for _, invalid := range []string{`C:\`, `C:\Games\..\`, `C:\Games\ \CLBB\`, `C:\Games\\CLBB\`, `Games\CLBB\`, `\\server\CLBB\`} {
		if validateException("applications", invalid) == nil {
			t.Errorf("accepted folder %q", invalid)
		}
	}
	if validateException("russia_applications", folder) == nil {
		t.Fatal("direct folder accepted for Russia routing")
	}
	c := fixture()
	c.Policy.Applications = []string{folder}
	config, err := coreConfig(c, "vpn", false)
	if err != nil {
		t.Fatal(err)
	}
	for _, item := range config["routing"].(obj)["rules"].([]any) {
		rule := item.(obj)
		processes, ok := rule["process"].([]string)
		if rule["outboundTag"] == "direct" && ok && len(processes) == 1 &&
			strings.HasSuffix(strings.ReplaceAll(processes[0], "\\", "/"), "/Games/CLBB/") {
			return
		}
	}
	t.Fatal("no direct folder rule")
}
func TestBaseToggles(t *testing.T) {
	c := fixture()
	c.Policy.Disabled = []string{"networks:lan", "networks:linklocal", "ports:discovery"}
	b, e := marshalCore(c, "ru-wg", false)
	if e != nil {
		t.Fatal(e)
	}
	for _, s := range []string{"192.168.0.0/24", "169.254.0.0/16", "5353"} {
		if strings.Contains(string(b), s) {
			t.Fatal("disabled base survives", s)
		}
	}
}
func TestKeyAndServerValidation(t *testing.T) {
	for _, bad := range []string{"evil:51820", "195.209.211.163:22"} {
		c := fixture()
		c.Profile.Endpoint = bad
		if validateConfig(c) == nil {
			t.Fatal("wrong server accepted")
		}
	}
	c := fixture()
	c.PrivateKey = strings.Repeat("A", 43) + "="
	if validateConfig(c) == nil {
		t.Fatal("zero key")
	}
}

func TestRussiaExitIsOptInAndOverridesOnlySelectedProcesses(t *testing.T) {
	c := fixture()
	ordinary, err := marshalCore(c, "vpn", false)
	if err != nil {
		t.Fatal(err)
	}
	if strings.Contains(string(ordinary), `"tag": "russia"`) {
		t.Fatal("Russia egress enabled by default")
	}
	c.Policy.BlueStacksRussia = true
	c.Policy.Applications = []string{`C:\Custom\BlueStacks\HD-Player.exe`}
	foundPath := false
	for _, value := range russiaApplications(c.Policy) {
		foundPath = foundPath || value == c.Policy.Applications[0]
	}
	if !foundPath {
		t.Fatal("Closed emulator custom path lost its physical-egress deny")
	}
	c.Policy.Ports = []string{"both:443:both"}
	c.Policy.DNS = []string{"1.1.1.1"}
	v, err := coreConfig(c, "vpn", false)
	if err != nil {
		t.Fatal(err)
	}
	rules := v["routing"].(obj)["rules"].([]any)
	russiaAt, directAt, dnsAt := -1, -1, -1
	for i, value := range rules {
		r := value.(obj)
		if r["outboundTag"] == "dns-out" {
			dnsAt = i
		}
		if r["outboundTag"] == "russia" && r["process"] != nil {
			russiaAt = i
			for _, name := range r["process"].([]string) {
				if strings.Contains(strings.ToLower(name), "discord") || name == "System" || name == "svchost.exe" {
					t.Fatal("Unrelated processes routed through Russia")
				}
			}
		}
		if r["outboundTag"] == "direct" && r["process"] != nil {
			directAt = i
		}
	}
	if russiaAt < 0 || russiaAt >= directAt || russiaAt >= dnsAt {
		t.Fatal("Direct/DNS exceptions override Russia-only policy")
	}
	if rules[len(rules)-1].(obj)["outboundTag"] != "vpn" {
		t.Fatal("Default Estonia route changed")
	}
	var russian obj
	for _, out := range v["outbounds"].([]any) {
		if out.(obj)["tag"] == "russia" {
			russian = out.(obj)
		}
	}
	if russian == nil || russian["streamSettings"].(obj)["sockopt"].(obj)["dialerProxy"] != "vpn" {
		t.Fatal("Russian proxy could leave outside authenticated WireGuard")
	}
	c.Policy.RussiaApplications = []string{"bad.exe\ninject"}
	if validateConfig(c) == nil {
		t.Fatal("Unvalidated Russia process rule")
	}
}

func TestDeadlockRelayRoutesDirectOnlyForUDP(t *testing.T) {
	c := fixture()
	for _, disabled := range []bool{false, true} {
		if disabled {
			c.Policy.Disabled = []string{"networks:deadlock-sdr"}
		}
		config, err := coreConfig(c, "ru-wg", false)
		if err != nil {
			t.Fatal(err)
		}
		found := false
		for _, entry := range config["routing"].(obj)["rules"].([]any) {
			rule := entry.(obj)
			addresses, _ := rule["ip"].([]string)
			for _, address := range addresses {
				if address == "155.133.248.36" {
					found = true
					if rule["network"] != "udp" || rule["outboundTag"] != "direct" || rule["port"] != "27015-27060" {
						t.Fatalf("unexpected relay rule: %v", rule)
					}
				}
			}
		}
		if found == disabled {
			t.Fatalf("relay route present=%v while disabled=%v", found, disabled)
		}
	}
}

func TestWireGuardSlash16ValidationAndFiltering(t *testing.T) {
	for _, good := range []string{"10.78.0.2/32", "10.78.0.255/32", "10.78.1.0/32", "10.78.1.1/32", "10.78.255.254/32"} {
		c := fixture()
		c.Profile.Address = good
		if err := validateConfig(c); err != nil {
			t.Fatalf("expected valid /16 client address %q, got %v", good, err)
		}
	}
	for _, bad := range []string{"10.78.0.0/32", "10.78.0.1/32", "10.78.255.255/32", "10.78.1.2/24", "10.79.0.2/32", "10.78.1.2"} {
		c := fixture()
		c.Profile.Address = bad
		if err := validateConfig(c); err == nil {
			t.Fatalf("expected rejection for client address %q", bad)
		}
	}
	for _, overlap := range []string{"10.78.1.0/24", "10.78.5.42", "10.78.0.0/16"} {
		if validateException("networks", overlap) == nil {
			t.Fatalf("expected overlap rejection for %q", overlap)
		}
	}
	if err := validateException("networks", "10.79.0.0/24"); err != nil {
		t.Fatalf("unexpected rejection for 10.79.0.0/24: %v", err)
	}

	c := fixture()
	c.Profile.Address = "10.78.1.42/32"
	c.Policy.BlueStacksRussia = true
	c.LAN = []string{"10.78.1.0/24", "192.168.0.0/24"}
	b, err := marshalCore(c, "ru-wg", false)
	if err != nil {
		t.Fatal(err)
	}
	s := string(b)
	if strings.Contains(s, `"10.78.1.0/24"`) {
		t.Fatal("10.78.1.0/24 should be stripped from LAN bypass rules")
	}
	if !strings.Contains(s, `"192.168.0.0/24"`) {
		t.Fatal("192.168.0.0/24 should remain in LAN bypass rules")
	}
	if !strings.Contains(s, `"10.78.0.1"`) {
		t.Fatal("Russia SOCKS gateway 10.78.0.1 must remain preserved")
	}
}
