// Collect relevant Gothic human swimming/wading animation records from local VDF/MOD archives.
// Read-only source access. No network, installation or registry changes.
package main

import (
	"archive/zip"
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
	if ver != 80 || n == 0 || n > 500000 || off < 296 || off+n*80 > uint64(st.Size()) {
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
		if length == 0 || length > maxEntry || p < off+n*80 || p+length > uint64(st.Size()) {
			fmt.Fprintf(report, "SKIP %s %s: invalid range\n", rel, name)
			continue
		}
		seen[name] = true
		// Only requested animation resources are copied; no sound/music or arbitrary archive files.
		dest := filepath.ToSlash(rel) + "/" + name
		out, e2 := zw.Create(dest)
		if e2 != nil {
			return count, e2
		}
		if _, e2 = io.CopyN(out, io.NewSectionReader(f, int64(p), int64(length)), int64(length)); e2 != nil {
			return count, e2
		}
		fmt.Fprintf(report, "%s %s %d bytes\n", rel, name, length)
		count++
	}
	return count, nil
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
