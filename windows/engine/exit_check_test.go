package main

import (
	"fmt"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"
)

func TestExitCheckStalledPrimary(t *testing.T) {
	primary := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { <-r.Context().Done() }))
	defer primary.Close()
	backup := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) { fmt.Fprint(w, "ip=192.0.2.1\r\n") }))
	defer backup.Close()
	if !checkExit(backup.Client(), [2]string{primary.URL, backup.URL}, "192.0.2.1", 900*time.Millisecond) {
		t.Fatal("stalled primary masked the working VPN")
	}
	if checkExit(backup.Client(), [2]string{backup.URL, primary.URL}, "192.0.2.2", 900*time.Millisecond) {
		t.Fatal("foreign exit accepted")
	}
}
