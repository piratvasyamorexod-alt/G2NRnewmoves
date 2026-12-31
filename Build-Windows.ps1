param([string]$Workspace = "")
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
if (!$Workspace) { $Workspace = Join-Path $root "_build" }
$template = Join-Path $Workspace "union-plugin-template"
$templateCommit = "42a8a0cb61a5390696cdbcfe1a918c9e1b25b6f8"
$build = Join-Path $Workspace "compiled"
$release = Join-Path $root "release"
$manifest = Get-Content (Join-Path $root "assets/animations/manifest.json") -Raw | ConvertFrom-Json
$pluginVersion = "$($manifest.version).0"
New-Item -ItemType Directory -Force -Path $Workspace, $release | Out-Null
function Check($msg) { if ($LASTEXITCODE -ne 0) { throw "$msg (code $LASTEXITCODE)" } }
if (!(Test-Path (Join-Path $template ".git"))) {
  git clone --no-checkout --depth 1 https://github.com/Patrix9999/union-plugin-template.git $template
  Check "Failed to fetch Union template"
}
git -C $template fetch --depth 1 origin $templateCommit
Check "Failed to fetch pinned Union template"
git -C $template checkout --detach --force $templateCommit
Check "Failed to select pinned Union template"
git -C $template submodule update --init --recursive
Check "Failed to fetch Union dependencies"
foreach ($source in @("Plugin.ipp", "sprint_state.hpp", "save_filter.hpp", "climb_slots.hpp", "climb_gate.hpp", "TurnT2.hpp", "TurnT2Data.hpp", "TurnR3Data.hpp", "gait_mode.hpp", "r3_tap.hpp", "turn_guard.hpp", "U2Trace.hpp", "NativeFallSlots.hpp", "FallPose.hpp", "FallPoseData.hpp", "VaultProbe.hpp")) {
  Copy-Item (Join-Path $root "src/$source") (Join-Path $template "src/$source") -Force
}
$cmake = Join-Path $template "CMakeLists.txt"
$body = [IO.File]::ReadAllText($cmake)
$body = $body.Replace("project(UnionPlugin", "project(G2NRSprint")
if ($body -notmatch "project\(G2NRSprint") { throw "Upstream CMake file changed" }
$body += "`r`n" + 'target_compile_options(G2NRSprint PRIVATE "$<$<COMPILE_LANGUAGE:CXX>:/utf-8>")' + "`r`n"
[IO.File]::WriteAllText($cmake, $body)
cmake -S $template -B $build -G "Visual Studio 17 2022" -A Win32 -DGOTHIC_API_G2A=ON "-DPROJECT_VERSION=$pluginVersion"
Check "CMake configure failed"
cmake --build $build --config Release --parallel 2
Check "C++ or VDF build failed"
$vdf = Join-Path $build "vdf/G2NRSprint.vdf"
if (!(Test-Path $vdf)) { throw "VDF not found at $vdf" }
python (Join-Path $root "tools/package.py") --code $vdf --out $release
Check "Animation verification or VDF packaging failed"
Write-Host "Complete installable G2NRSprint VDF and ZIP are in release/."
