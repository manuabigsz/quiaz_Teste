// Quiz geek da ilha: servidor do quiz com ranking compartilhado.
// Rodar: go run .   (ou: go run . -addr :9000)
package main

import (
	_ "embed"
	"encoding/json"
	"flag"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"sort"
	"strings"
	"sync"
	"time"
)

//go:embed index.html
var page []byte

type Score struct {
	Name string `json:"name"`
	Pts  int    `json:"pts"`
	Ok   int    `json:"ok"`
	At   int64  `json:"at"`
}

var (
	mu     sync.Mutex
	scores []Score
	file   = "ranking.json"
)

func save() {
	b, _ := json.MarshalIndent(scores, "", "  ")
	if err := os.WriteFile(file, b, 0o644); err != nil {
		log.Println("erro ao salvar ranking:", err)
	}
}

func handleScores(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Content-Type", "application/json")
	mu.Lock()
	defer mu.Unlock()
	switch r.Method {
	case http.MethodGet:
		out := append([]Score{}, scores...)
		sort.Slice(out, func(i, j int) bool { return out[i].Pts > out[j].Pts })
		json.NewEncoder(w).Encode(out)
	case http.MethodPost:
		var s Score
		if err := json.NewDecoder(http.MaxBytesReader(w, r.Body, 1024)).Decode(&s); err != nil {
			http.Error(w, `{"error":"json inválido"}`, http.StatusBadRequest)
			return
		}
		s.Name = strings.TrimSpace(s.Name)
		if s.Name == "" || len([]rune(s.Name)) > 30 || s.Pts < 0 || s.Pts > 120000 || s.Ok < 0 || s.Ok > 40 {
			http.Error(w, `{"error":"dados inválidos"}`, http.StatusBadRequest)
			return
		}
		for _, x := range scores {
			if strings.EqualFold(x.Name, s.Name) {
				http.Error(w, `{"error":"nome já jogou"}`, http.StatusConflict)
				return
			}
		}
		s.At = time.Now().UnixMilli()
		scores = append(scores, s)
		save()
		log.Printf("%s fez %d pontos (%d acertos)", s.Name, s.Pts, s.Ok)
		w.WriteHeader(http.StatusCreated)
		json.NewEncoder(w).Encode(s)
	case http.MethodDelete: // zera o ranking: curl -X DELETE http://localhost:8080/api/scores
		if !isLocal(r) {
			http.Error(w, `{"error":"só da máquina que roda o servidor"}`, http.StatusForbidden)
			return
		}
		scores = nil
		save()
		w.WriteHeader(http.StatusNoContent)
	default:
		http.Error(w, "", http.StatusMethodNotAllowed)
	}
}

func isLocal(r *http.Request) bool {
	host, _, _ := net.SplitHostPort(r.RemoteAddr)
	ip := net.ParseIP(host)
	return ip != nil && ip.IsLoopback()
}

func localIPs() []string {
	var ips []string
	addrs, _ := net.InterfaceAddrs()
	for _, a := range addrs {
		if n, ok := a.(*net.IPNet); ok && !n.IP.IsLoopback() && n.IP.To4() != nil {
			ips = append(ips, n.IP.String())
		}
	}
	return ips
}

func main() {
	addr := flag.String("addr", ":8080", "endereço e porta")
	flag.Parse()
	if p := os.Getenv("PORT"); p != "" {
		*addr = ":" + p
	}
	if b, err := os.ReadFile(file); err == nil {
		json.Unmarshal(b, &scores)
	}
	http.HandleFunc("/api/scores", handleScores)
	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/" {
			http.NotFound(w, r)
			return
		}
		w.Header().Set("Content-Type", "text/html; charset=utf-8")
		w.Write(page)
	})
	_, port, _ := net.SplitHostPort(*addr)
	fmt.Println("Quiz geek da ilha rodando! Mande este endereço pra galera:")
	for _, ip := range localIPs() {
		fmt.Printf("  http://%s:%s\n", ip, port)
	}
	fmt.Printf("  (nesta máquina: http://localhost:%s)\n", port)
	log.Fatal(http.ListenAndServe(*addr, nil))
}
