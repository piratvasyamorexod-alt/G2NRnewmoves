package main

import (
	"archive/zip"
	"bytes"
	"compress/zlib"
	"encoding/binary"
	"io"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func put(w io.Writer, values ...uint32) {
	for _, v := range values {
		_ = binary.Write(w, binary.LittleEndian, v)
	}
}
func packStream(data []byte) []byte {
	var b bytes.Buffer
	put(&b, uint32(len(data)), 8192, uint32((len(data)+8191)/8192))
	for i := 0; i < len(data); i += 8192 {
		end := i + 8192
		if end > len(data) {
			end = len(data)
		}
		var c bytes.Buffer
		z := zlib.NewWriter(&c)
		z.Write(data[i:end])
		z.Close()
		put(&b, uint32(end-i), uint32(c.Len()), 8192)
		b.Write(c.Bytes())
	}
	return b.Bytes()
}
func makeArchive(t *testing.T, path string, flag uint32, entries map[string][]byte, corruptName string) {
	t.Helper()
	var cat, payload bytes.Buffer
	pos := uint32(296 + 80*len(entries))
	for name, raw := range entries {
		item := bytes.Repeat([]byte{' '}, 64)
		copy(item, []byte(name))
		cat.Write(item)
		blob := raw
		if flag == 160 {
			blob = packStream(raw)
			if name == corruptName {
				blob = []byte("bad")
			}
		}
		put(&cat, pos, uint32(len(raw)), 0, 0)
		payload.Write(blob)
		pos += uint32(len(blob))
	}
	var b bytes.Buffer
	b.Write(make([]byte, 256))
	b.WriteString("PSVDSC_V2.00\r\n\r\n")
	put(&b, uint32(len(entries)), uint32(len(entries)), 0x59812800, uint32(payload.Len()), 296, flag)
	b.Write(cat.Bytes())
	b.Write(payload.Bytes())
	if err := os.WriteFile(path, b.Bytes(), 0600); err != nil {
		t.Fatal(err)
	}
}
func TestCollectCompressedAndVanilla(t *testing.T) {
	root := t.TempDir()
	data := filepath.Join(root, "Data")
	mods := filepath.Join(data, "ModVDF")
	system := filepath.Join(root, "System")
	os.MkdirAll(mods, 0700)
	os.MkdirAll(system, 0700)
	sample := append(bytes.Repeat([]byte{0x71}, 16384), []byte("last block")...)
	makeArchive(t, filepath.Join(mods, "Test.mod"), 160, map[string][]byte{"HUMANS-S_SWIMF.MAN": sample, "HUMANS.MSB": []byte("graph"), "HUMANS-S_SWIMB.MAN": []byte("invalid"), "OTHER.OGG": []byte("exclude")}, "HUMANS-S_SWIMB.MAN")
	makeArchive(t, filepath.Join(data, "Stock.vdf"), 80, map[string][]byte{"HUMANS-S_SWIMF.MAN": []byte("stock")}, "")
	os.WriteFile(filepath.Join(system, "Test.ini"), []byte("[INFO]\nsecret=do not copy\n[FILES]\nVDF=Test.mod  Extra.mod\n"), 0600)
	out := filepath.Join(root, "sources.zip")
	n, e := collect(root, out)
	if e != nil || n != 3 {
		t.Fatalf("n=%d err=%v", n, e)
	}
	z, e := zip.OpenReader(out)
	if e != nil {
		t.Fatal(e)
	}
	defer z.Close()
	found := map[string][]byte{}
	for _, f := range z.File {
		r, e := f.Open()
		if e != nil {
			t.Fatal(e)
		}
		b, e := io.ReadAll(r)
		r.Close()
		if e != nil {
			t.Fatal(e)
		}
		found[f.Name] = b
	}
	if !bytes.Equal(found["Data/ModVDF/Test.mod/HUMANS-S_SWIMF.MAN"], sample) {
		t.Fatal("compressed payload mismatch")
	}
	if string(found["Data/Stock.vdf/HUMANS-S_SWIMF.MAN"]) != "stock" {
		t.Fatal("native payload mismatch")
	}
	if len(found) != 4 {
		t.Fatalf("unexpected files: %v", found)
	}
	m := string(found["manifest.txt"])
	for _, want := range []string{"PROFILE Test.ini VDF=Test.mod  Extra.mod", "flag=160 timestamp_dos=59812800", "HUMANS-S_SWIMB.MAN: compressed:"} {
		if !strings.Contains(m, want) {
			t.Fatalf("missing %q in manifest", want)
		}
	}
	if strings.Contains(m, "secret") {
		t.Fatal("unrelated INI content included")
	}
}
