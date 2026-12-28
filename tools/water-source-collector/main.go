// Collect relevant Gothic human swimming/wading animation records from local VDF/MOD archives.
// Read-only source access. No network, installation or registry changes.
package main

import (
	"archive/zip"
	"bufio"
	"bytes"
	"compress/zlib"
	"encoding/binary"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
	"time"
)

const maxEntry = 32 << 20

func wanted(name string) bool {
	name = strings.ToUpper(name)
	if !strings.HasPrefix(name, "HUMANS") {
		return false
	}
	if name == "HUMANS.MSB" || name == "HUMANS.MDH" {
		return true
	}
	if !strings.HasSuffix(name, ".MAN") {
		return false
	}
	return strings.Contains(name, "SWIM") || strings.Contains(name, "WALKW") || strings.Contains(name, "DIVE") || name == "HUMANS-S_RUNL.MAN" || name == "HUMANS-S_WALK.MAN"
}

// Read exactly the ZippedStream payload described in ZenKit Vfs.cc.
// Only relevant non-audio entries are handled; corrupt or nonstandard blocks are reported.
func decodeZipped(f *os.File, offset, limit, length uint64) ([]byte, error) {
	if limit < offset || limit-offset < 12 {
		return nil, fmt.Errorf("truncated stream")
	}
	r := io.NewSectionReader(f, int64(offset), int64(limit-offset))
	header := make([]byte, 12)
	if _, err := io.ReadFull(r, header); err != nil {
		return nil, err
	}
	total := uint64(binary.LittleEndian.Uint32(header))
	block := uint64(binary.LittleEndian.Uint32(header[4:]))
	count := uint64(binary.LittleEndian.Uint32(header[8:]))
	if total != length || block == 0 || block > maxEntry || count != (total+block-1)/block || count > maxEntry/12 {
		return nil, fmt.Errorf("invalid compressed stream header")
	}
	out := make([]byte, 0, int(total))
	for i := uint64(0); i < count; i++ {
		if _, err := io.ReadFull(r, header); err != nil {
			return nil, err
		}
		raw := uint64(binary.LittleEndian.Uint32(header))
		compressed := uint64(binary.LittleEndian.Uint32(header[4:]))
		blockField := uint64(binary.LittleEndian.Uint32(header[8:]))
		expect := block
		if left := total - uint64(len(out)); left < expect {
			expect = left
		}
		if raw != expect || blockField != block || compressed == 0 || compressed > maxEntry {
			return nil, fmt.Errorf("invalid compressed block header")
		}
		data := make([]byte, int(compressed))
		if _, err := io.ReadFull(r, data); err != nil {
			return nil, err
		}
		zr, err := zlib.NewReader(bytes.NewReader(data))
		if err != nil {
			return nil, err
		}
		// Limit output to the advertised size + 1 and force checksum/EOF validation.
		decoded, err := io.ReadAll(io.LimitReader(zr, int64(raw)+1))
		closeErr := zr.Close()
		if err != nil {
			return nil, err
		}
		if closeErr != nil {
			return nil, closeErr
		}
		if uint64(len(decoded)) != raw {
			return nil, fmt.Errorf("compressed block size mismatch")
		}
		out = append(out, decoded...)
	}
	if uint64(len(out)) != length {
		return nil, fmt.Errorf("compressed entry size mismatch")
	}
	return out, nil
}
func readArchive(path, rel string, zw *zip.Writer, report *strings.Builder) (int, error) {
	f, err := os.Open(path)
	if err != nil {
		return 0, err
	}
	defer f.Close()
	st, err := f.Stat()
	if err != nil {
		return 0, err
	}
	head := make([]byte, 296)
	if _, err = io.ReadFull(f, head); err != nil {
		return 0, err
	}
	if !strings.HasPrefix(string(head[256:272]), "PSVDSC_V2.00") {
		return 0, fmt.Errorf("unsupported VDF signature")
	}
	n := uint64(binary.LittleEndian.Uint32(head[272:]))
	off := uint64(binary.LittleEndian.Uint32(head[288:]))
	ver := binary.LittleEndian.Uint32(head[292:])
	if off == 0 {
		off = 296
	}
	stamp := binary.LittleEndian.Uint32(head[280:])
	fmt.Fprintf(report, "ARCHIVE %s flag=%d timestamp_dos=%08x size=%d\n", rel, ver, stamp, st.Size())
	if (ver != 80 && ver != 160) || n == 0 || n > 500000 || off < 296 || off+n*80 > uint64(st.Size()) {
		return 0, fmt.Errorf("invalid VDF catalog")
	}
	if _, err = f.Seek(int64(off), io.SeekStart); err != nil {
		return 0, err
	}
	catalog := make([]byte, n*80)
	if _, err = io.ReadFull(f, catalog); err != nil {
		return 0, err
	}
	count := 0
	seen := map[string]bool{}
	for i := uint64(0); i < n; i++ {
		e := catalog[i*80 : (i+1)*80]
		name := strings.ToUpper(strings.Trim(string(e[:64]), " \x00"))
		p := uint64(binary.LittleEndian.Uint32(e[64:]))
		length := uint64(binary.LittleEndian.Uint32(e[68:]))
		typ := binary.LittleEndian.Uint32(e[72:])
		if typ&0x80000000 != 0 || !wanted(name) {
			continue
		}
		if strings.ContainsAny(name, "/\\:") || strings.Contains(name, "..") || seen[name] {
			continue
		}
		limit := uint64(st.Size())
		// Normal archives can place data before the catalog; do not overlap its bytes.
		if p < off {
			limit = off
		} else if p < off+n*80 {
			limit = 0
		}
		if length == 0 || length > maxEntry || p < 296 || p >= limit || (ver == 80 && length > limit-p) {
			fmt.Fprintf(report, "SKIP %s %s: invalid range\n", rel, name)
			continue
		}
		var decoded []byte
		if ver == 160 {
			decoded, err = decodeZipped(f, p, limit, length)
			if err != nil {
				fmt.Fprintf(report, "SKIP %s %s: compressed: %v\n", rel, name, err)
				continue
			}
		}
		seen[name] = true
		// Only requested animation resources are copied; no sound/music or arbitrary archive files.
		dest := filepath.ToSlash(rel) + "/" + name
		out, e2 := zw.Create(dest)
		if e2 != nil {
			return count, e2
		}
		if ver == 160 {
			_, e2 = out.Write(decoded)
		} else {
			_, e2 = io.CopyN(out, io.NewSectionReader(f, int64(p), int64(length)), int64(length))
		}
		if e2 != nil {
			return count, e2
		}
		fmt.Fprintf(report, "%s %s %d bytes\n", rel, name, length)
		count++
	}
	return count, nil
}

// Record only filenames and [FILES] VDF declarations; never copy entire INI files.
func profiles(root string, report *strings.Builder) {
	dir := filepath.Join(root, "System")
	entries, err := os.ReadDir(dir)
	if err != nil {
		return
	}
	for _, d := range entries {
		if d.IsDir() || d.Type()&os.ModeSymlink != 0 || !strings.EqualFold(filepath.Ext(d.Name()), ".ini") {
			continue
		}
		info, err := d.Info()
		if err != nil || info.Size() > 1<<20 {
			continue
		}
		f, err := os.Open(filepath.Join(dir, d.Name()))
		if err != nil {
			continue
		}
		scanner := bufio.NewScanner(f)
		inFiles := false
		for scanner.Scan() {
			line := strings.TrimSpace(strings.TrimPrefix(scanner.Text(), "\ufeff"))
			if strings.HasPrefix(line, "[") {
				inFiles = strings.EqualFold(line, "[FILES]")
				continue
			}
			if !inFiles {
				continue
			}
			key, value, ok := strings.Cut(line, "=")
			if !ok || !strings.EqualFold(strings.TrimSpace(key), "VDF") {
				continue
			}
			// Only archive basenames, not arbitrary INI content or paths.
			value = strings.SplitN(value, ";", 2)[0]
			var names []string
			for _, token := range strings.Split(value, "  ") {
				token = strings.Trim(strings.TrimSpace(token), "\"")
				token = filepath.Base(strings.ReplaceAll(token, "\\", "/"))
				ext := strings.ToLower(filepath.Ext(token))
				if (ext == ".mod" || ext == ".vdf") && !strings.ContainsAny(token, "\r\n") {
					names = append(names, token)
				}
			}
			if len(names) > 0 {
				fmt.Fprintf(report, "PROFILE %s VDF=%s\n", d.Name(), strings.Join(names, "  "))
			}
		}
		f.Close()
	}
}
func collect(root, outPath string) (int, error) {
	root, err := filepath.Abs(root)
	if err != nil {
		return 0, err
	}
	data := filepath.Join(root, "Data")
	if _, err = os.Stat(data); err != nil {
		return 0, fmt.Errorf("select Gothic folder containing Data: %w", err)
	}
	f, err := os.Create(outPath)
	if err != nil {
		return 0, err
	}
	zw := zip.NewWriter(f)
	var report strings.Builder
	fmt.Fprintln(&report, "COLLECTOR v2; candidate files only; active GothicStarter profile not determined")
	profiles(root, &report)
	total := 0
	walkErr := filepath.WalkDir(data, func(path string, d os.DirEntry, e error) error {
		if e != nil {
			fmt.Fprintln(&report, "ERROR", e)
			return nil
		}
		if d.Type()&os.ModeSymlink != 0 {
			return nil
		}
		if d.IsDir() {
			return nil
		}
		ext := strings.ToLower(filepath.Ext(path))
		if ext != ".vdf" && ext != ".mod" {
			return nil
		}
		rel, _ := filepath.Rel(root, path)
		n, e := readArchive(path, rel, zw, &report)
		total += n
		if e != nil {
			fmt.Fprintln(&report, "SKIP", rel, e)
		}
		return nil
	})
	// Also support loose native compiled animations, without reading unrelated files.
	loose := filepath.Join(root, "_work", "Data", "Anims", "_compiled")
	if entries, e := os.ReadDir(loose); e == nil {
		for _, d := range entries {
			if d.IsDir() || d.Type()&os.ModeSymlink != 0 || !wanted(d.Name()) {
				continue
			}
			info, e := d.Info()
			if e != nil || info.Size() <= 0 || info.Size() > maxEntry {
				continue
			}
			in, e := os.Open(filepath.Join(loose, d.Name()))
			if e != nil {
				continue
			}
			w, e := zw.Create("LOOSE/" + strings.ToUpper(d.Name()))
			if e == nil {
				_, e = io.Copy(w, in)
			}
			in.Close()
			if e != nil {
				fmt.Fprintln(&report, "ERROR loose", d.Name(), e)
				continue
			}
			total++
			fmt.Fprintln(&report, "LOOSE", d.Name(), info.Size())
		}
	}
	fmt.Fprintln(&report, "TOTAL", total)
	w, e := zw.Create("manifest.txt")
	if e == nil {
		_, e = io.WriteString(w, report.String())
	}
	if e == nil {
		e = walkErr
	}
	if ce := zw.Close(); e == nil {
		e = ce
	}
	if ce := f.Close(); e == nil {
		e = ce
	}
	return total, e
}
func main() {
	root := "."
	if len(os.Args) > 1 {
		root = os.Args[1]
	}
	if len(os.Args) == 1 {
		// double-click from any folder or copy alongside Gothic's Data directory
		if exe, e := os.Executable(); e == nil {
			dir := filepath.Dir(exe)
			for _, test := range []string{dir, filepath.Dir(dir), "."} {
				if st, e := os.Stat(filepath.Join(test, "Data")); e == nil && st.IsDir() {
					root = test
					break
				}
			}
		}
	}
	dest := filepath.Join(root, "G2NR_WaterSources_"+time.Now().Format("20060102_150405")+".zip")
	if len(os.Args) > 2 {
		dest = os.Args[2]
	}
	n, e := collect(root, dest)
	if e != nil {
		fmt.Println("ERROR:", e)
	} else {
		fmt.Printf("Saved %d animation records to %s\n", n, dest)
	}
	if len(os.Args) == 1 {
		fmt.Println("Press Enter to close.")
		fmt.Scanln()
	}
	if e != nil || n == 0 {
		os.Exit(1)
	}
}
