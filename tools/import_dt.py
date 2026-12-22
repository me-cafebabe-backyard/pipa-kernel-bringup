#!/usr/bin/env python3
"""Import the 12 remaining Xiaomi SM8250 overlay device trees from the
pipa-t-oss vendor-DT drop into the kernel worktree, mirroring the proven
pipa process. Run from anywhere; paths are absolute.

Per board: transitively collect its non-CAF DT files from the drop, place
each in xiaomi/<dev>/ (or xiaomi/ when shared by 2+ boards), rewrite
includes (CAF -> arm64/vendor/qcom/..., shared xiaomi -> arm64/vendor/qcom/
xiaomi/..., sibling -> bare), normalize leading spaces to tabs (8-col), and
add a provenance header. Then it is up to the caller to wire qcom/Makefile
and build.

This file lives in the bringup repo (reusable tooling); it is NOT part of,
referenced by, or imported into the kernel repository.
"""
import subprocess, os, re, sys, collections

MAIN = "/mnt/zpool/nvme-0/workspace/linux-kernel/android-4.19"
DROP = "623dd5bf821e"                 # pipa-t-oss vendor-DT drop
BASE = "losqckona/lineage-20"         # LineageOS qcom sm8250 base
WT   = "/android/common/kernel/xiaomi/sm8250-pipa"
DST  = os.path.join(WT, "arch/arm64/boot/dts/vendor/qcom/xiaomi")
QCOMREL = "arch/arm64/boot/dts/vendor/qcom"

DEVICES = ["alioth","apollo","cas","cmi","dagu","elish","enuma",
           "lmi","munch","psyche","thyme","umi"]
COMMON = "xiaomi-sm8250-common.dtsi"   # already imported (shared)
INCLUDE_RE = re.compile(r'#\s*include\s+"([^"]+)"')

def sh(args):
    return subprocess.run(args, capture_output=True, text=True)

def git_show(ref, path):
    r = sh(["git","-C",MAIN,"show",f"{ref}:{path}"])
    return r.stdout if r.returncode == 0 else None

def ls_tree(ref, path):
    return sh(["git","-C",MAIN,"ls-tree","-r","--name-only",ref,path]).stdout.split()

# basename -> relative path under qcom/ in BASE (prefer flat qcom/<bn>)
base_paths = ls_tree(BASE, QCOMREL)
caf_map = {}
for p in base_paths:
    rel = os.path.relpath(p, QCOMREL)          # e.g. kona.dtsi, display/kona-sde-display.dtsi
    bn = os.path.basename(p)
    if bn not in caf_map or "/" not in rel:    # prefer the flat qcom/<bn>
        caf_map[bn] = rel
def is_caf(bn): return bn in caf_map

def rewrite_includes(text, sibling_set, shared_set):
    def repl(m):
        inc = m.group(1); bn = os.path.basename(inc)
        if is_caf(bn):
            return f'#include "arm64/vendor/qcom/{caf_map[bn]}"'
        if bn in shared_set:
            return f'#include "arm64/vendor/qcom/xiaomi/{bn}"'
        if bn in sibling_set:
            return f'#include "{bn}"'
        # unknown: leave as-is but flag
        print(f"  !! UNKNOWN include target: {inc}", file=sys.stderr)
        return m.group(0)
    return INCLUDE_RE.sub(repl, text)

def to_tabs(text):
    """Normalize leading whitespace to 8-col tabs (spaces -> nearest tab)."""
    out = []
    for line in text.split("\n"):
        m = re.match(r'^([ \t]*)(.*)$', line)
        ws, rest = m.group(1), m.group(2)
        if rest == "":
            out.append(""); continue
        col = 0
        for ch in ws:
            col = col + (8 - col % 8) if ch == "\t" else col + 1
        ntabs = (col + 4) // 8          # round to nearest tab
        out.append("\t" * ntabs + rest)
    return "\n".join(out)

# 1. collect each device's non-CAF file set (transitive)
dev_files = {}
inc_count = collections.Counter()
for dev in DEVICES:
    seen, stack = set(), [f"{dev}-sm8250-overlay.dts"]
    while stack:
        bn = stack.pop()
        if bn in seen: continue
        seen.add(bn)
        text = git_show(DROP, f"qcom/{bn}")
        if text is None:
            print(f"  !! missing in drop: qcom/{bn} (dev {dev})", file=sys.stderr); continue
        for inc in INCLUDE_RE.findall(text):
            ibn = os.path.basename(inc)
            if not is_caf(ibn):
                stack.append(ibn)
    seen.discard(COMMON)
    dev_files[dev] = seen
    for bn in seen: inc_count[bn] += 1

# 2. placement: shared (2+ devices) -> xiaomi/, else device dir
shared_set = {COMMON} | {bn for bn,c in inc_count.items() if c >= 2}
print("SHARED (->xiaomi/):", sorted(shared_set))

# 3. import files
os.makedirs(DST, exist_ok=True)
placed = {}
for dev in DEVICES:
    ddir = os.path.join(DST, dev); os.makedirs(ddir, exist_ok=True)
    for bn in sorted(dev_files[dev]):
        dest_dir = DST if bn in shared_set else ddir
        placed.setdefault(bn, dest_dir)
for dev in DEVICES:
    for bn in sorted(dev_files[dev]):
        dest_dir = placed[bn]
        text = git_show(DROP, f"qcom/{bn}")
        if text is None: continue
        sibling_set = dev_files[dev] | shared_set
        text = rewrite_includes(text, sibling_set, shared_set)
        text = to_tabs(text)
        header = f"/* From the pipa-t-oss OEM drop: qcom/{bn} */\n"
        path = os.path.join(dest_dir, bn)
        if os.path.exists(path):   # shared file written once
            continue
        with open(path, "w") as f:
            f.write(header + text)
print("Wrote", len(placed), "files")
for bn, d in sorted(placed.items()):
    print("  ", os.path.relpath(os.path.join(d, bn), DST))
