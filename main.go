// Quiz da ilha: servidor dos quizzes com ranking compartilhado.
// Serve o quiz geek em /, o de conhecimentos gerais em /geral/, o de games em /jogos/
// o de sobrevivência em /sobrevivencia/ e o da fazenda em /fazenda/,
// cada um com seu ranking.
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
var pageGeek []byte

//go:embed geral.html
var pageGeral []byte

//go:embed jogos.html
var pageJogos []byte

//go:embed sobrevivencia.html
var pageSobrev []byte

//go:embed fazenda.html
var pageFazenda []byte

type Score struct {
	Name string `json:"name"`
	Pts  int    `json:"pts"`
	Ok   int    `json:"ok"`
	At   int64  `json:"at"`
}

type Quiz struct {
	page   []byte
	file   string
	scores []Score
}

var mu sync.Mutex

func (q *Quiz) save() {
	b, _ := json.MarshalIndent(q.scores, "", "  ")
	if err := os.WriteFile(q.file, b, 0o644); err != nil {
		log.Println("erro ao salvar ranking:", err)
	}
}

func (q *Quiz) handleScores(w http.ResponseWriter, r *http.Request) {
	w.Header().Set("Content-Type", "application/json")
	mu.Lock()
	defer mu.Unlock()
	switch r.Method {
	case http.MethodGet:
		out := append([]Score{}, q.scores...)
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
		for _, x := range q.scores {
			if strings.EqualFold(x.Name, s.Name) {
				http.Error(w, `{"error":"nome já jogou"}`, http.StatusConflict)
				return
			}
		}
		s.At = time.Now().UnixMilli()
		q.scores = append(q.scores, s)
		q.save()
		log.Printf("[%s] %s fez %d pontos (%d acertos)", q.file, s.Name, s.Pts, s.Ok)
		w.WriteHeader(http.StatusCreated)
		json.NewEncoder(w).Encode(s)
	case http.MethodDelete: // zera o ranking: curl -X DELETE http://localhost:8080/api/scores
		if !isLocal(r) {
			http.Error(w, `{"error":"só da máquina que roda o servidor"}`, http.StatusForbidden)
			return
		}
		q.scores = nil
		q.save()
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
	http.HandleFunc("/healthz", func(w http.ResponseWriter, r *http.Request) { w.Write([]byte("ok")) })
	for prefix, q := range map[string]*Quiz{
		"/":               {page: pageGeek, file: "ranking.json"},
		"/geral/":         {page: pageGeral, file: "ranking-geral.json"},
		"/jogos/":         {page: pageJogos, file: "ranking-jogos.json"},
		"/sobrevivencia/": {page: pageSobrev, file: "ranking-sobrevivencia.json"},
		"/fazenda/":       {page: pageFazenda, file: "ranking-fazenda.json"},
	} {
		prefix, q := prefix, q // go 1.20: cada volta do laço precisa da sua própria cópia
		if b, err := os.ReadFile(q.file); err == nil {
			json.Unmarshal(b, &q.scores)
		}
		http.HandleFunc(prefix+"api/scores", q.handleScores)
		http.HandleFunc(prefix, func(w http.ResponseWriter, r *http.Request) {
			if r.URL.Path != prefix {
				http.NotFound(w, r)
				return
			}
			w.Header().Set("Content-Type", "text/html; charset=utf-8")
			w.Write(q.page)
		})
	}
	_, port, _ := net.SplitHostPort(*addr)
	fmt.Println("Quiz da ilha rodando! Mande um destes endereços pra galera:")
	for _, ip := range localIPs() {
		fmt.Printf("  Quiz geek:                 http://%s:%s/\n", ip, port)
		fmt.Printf("  Quiz conhecimentos gerais: http://%s:%s/geral/\n", ip, port)
		fmt.Printf("  Quiz games/Marvel/animes:  http://%s:%s/jogos/\n", ip, port)
		fmt.Printf("  Quiz sobrevivência:        http://%s:%s/sobrevivencia/\n", ip, port)
		fmt.Printf("  Quiz da fazenda:           http://%s:%s/fazenda/\n", ip, port)
	}
	fmt.Printf("  (nesta máquina: http://localhost:%s)\n", port)
	log.Fatal(http.ListenAndServe(*addr, nil))
}
