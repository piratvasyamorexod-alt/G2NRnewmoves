$ErrorActionPreference = "Stop"
$root = (Resolve-Path "$PSScriptRoot/../..").Path
$template = Join-Path $root "_r1c_build/union-plugin-template"
$build = Join-Path $root "_r1c_build/compiled"
function Check($msg) { if ($LASTEXITCODE -ne 0) { throw "$msg (code $LASTEXITCODE)" } }
New-Item -ItemType Directory -Force -Path (Split-Path $template) | Out-Null
git clone --no-checkout --depth 1 https://github.com/Patrix9999/union-plugin-template.git $template
Check "Failed to fetch template"
git -C $template fetch --depth 1 origin 42a8a0cb61a5390696cdbcfe1a918c9e1b25b6f8
Check "Failed to fetch pinned template"
git -C $template checkout --detach --force 42a8a0cb61a5390696cdbcfe1a918c9e1b25b6f8
Check "Failed to select template"
git -C $template submodule update --init --recursive
Check "Failed to fetch dependencies"
Copy-Item "$PSScriptRoot/Plugin.ipp" "$template/src/Plugin.ipp" -Force
Copy-Item "$root/src/save_filter.hpp" "$template/src/save_filter.hpp" -Force
$cmake = Join-Path $template "CMakeLists.txt"
$body = [IO.File]::ReadAllText($cmake).Replace("project(UnionPlugin", "project(R1C")
if ($body -notmatch "project\(R1C") { throw "Upstream CMake changed" }
[IO.File]::WriteAllText($cmake,$body)
cmake -S $template -B $build -G "Visual Studio 17 2022" -A Win32 -DGOTHIC_API_G2A=ON "-DPROJECT_VERSION=1.1.0.0"
Check "Configure failed"
cmake --build $build --config Release --parallel 2
Check "Build failed"
python "$PSScriptRoot/package.py" "$build/vdf/R1C.vdf" "$root/release/R1C.vdf"
Check "Packaging failed"
