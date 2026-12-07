param([string]$ScenePath,[string]$OutDirectory,[string]$ConfigPath)
$ErrorActionPreference='Stop'
$projectRoot=(Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
. (Join-Path $projectRoot '.runtime/facefit/measurement_gate.ps1')
$engine='C:/Program Files/Blender Foundation/Blender 5.3/blender.exe'
$worker=Join-Path $PSScriptRoot 'dmv_blender_worker.py'
$python=Join-Path $projectRoot '.runtime/python_psf_31210/bin/python.exe'
$broker=Join-Path $PSScriptRoot 'dmv_serial.py'
$laneConfig=Get-Content -LiteralPath $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
$owner=if($laneConfig.owner){$laneConfig.owner}else{'oci_head'}
New-Item -ItemType Directory -Path $OutDirectory -Force | Out-Null
$sourceHash=(Get-FileHash -LiteralPath $ScenePath -Algorithm SHA256).Hash
$absoluteOut=[IO.Path]::GetFullPath($OutDirectory)
if (-not $absoluteOut.StartsWith($projectRoot+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Validation output outside project' }
$relativeOut=$absoluteOut.Substring($projectRoot.Length+1)
$reuseExport=$false
$oldExport=Join-Path $OutDirectory 'export.json'
$oldDims=Join-Path $OutDirectory 'independent_dimensions.json'
$oldObj=Join-Path $OutDirectory 'body_check.obj'
if ((Test-Path -LiteralPath $oldExport) -and (Test-Path -LiteralPath $oldDims) -and (Test-Path -LiteralPath $oldObj)) {
 $e=Get-Content -LiteralPath $oldExport -Raw | ConvertFrom-Json
 $d=Get-Content -LiteralPath $oldDims -Raw | ConvertFrom-Json
 $reuseExport=($e.source_sha256 -eq $sourceHash) -and $e.source_unchanged -and ($d.model_sha256 -eq (Get-FileHash -LiteralPath $oldObj -Algorithm SHA256).Hash)
}
if (-not $reuseExport) {
& $python $broker --owner $owner --kind validate --label body_validation -- $engine --factory-startup --disable-autoexec --python-exit-code 1 -b -t 4 --python $worker -- --action export --scene $ScenePath --out (Join-Path $OutDirectory 'export.json') --config $ConfigPath *> (Join-Path $OutDirectory 'export.log')
if ($LASTEXITCODE -ne 0) { throw 'Body export failed' }
}
& node (Join-Path $PSScriptRoot 'verify_obj_dimensions.mjs') (Join-Path $relativeOut 'body_check.obj') (Join-Path $relativeOut 'measurement_protocol.json') (Join-Path $relativeOut 'independent_dimensions.json') *> (Join-Path $OutDirectory 'dimensions.log')
if ($LASTEXITCODE -ne 0) { throw 'Dimensions failed' }
& node (Join-Path $PSScriptRoot 'verify_human_regions.mjs') (Join-Path $relativeOut 'body_check.obj') (Join-Path $relativeOut 'measurement_protocol.json') (Join-Path $relativeOut 'region_scan.json') *> (Join-Path $OutDirectory 'regions.log')
if ($LASTEXITCODE -ne 0) { throw 'Regions failed' }
& $python $broker --owner $owner --kind validate --label body_validation -- $engine --factory-startup --disable-autoexec --python-exit-code 1 -b -t 4 --python (Join-Path $PSScriptRoot 'audit_human_surface.py') -- --scene $ScenePath --output (Join-Path $OutDirectory 'body_surface.json') *> (Join-Path $OutDirectory 'surface.log')
if ($LASTEXITCODE -ne 0) { throw 'Body surface audit failed' }
& $python $broker --owner $owner --kind validate --label body_validation -- $engine --factory-startup --disable-autoexec --python-exit-code 1 -b -t 4 --python $worker -- --action contacts --scene $ScenePath --out (Join-Path $OutDirectory 'contact_audit.json') --config $ConfigPath *> (Join-Path $OutDirectory 'contacts.log')
if ($LASTEXITCODE -ne 0) { throw 'Contact audit failed' }
$dims=Get-Content -LiteralPath (Join-Path $relativeOut 'independent_dimensions.json') -Raw | ConvertFrom-Json
$regions=Get-Content -LiteralPath (Join-Path $relativeOut 'region_scan.json') -Raw | ConvertFrom-Json
$body=Get-Content -LiteralPath (Join-Path $OutDirectory 'body_surface.json') -Raw | ConvertFrom-Json
$contacts=Get-Content -LiteralPath (Join-Path $OutDirectory 'contact_audit.json') -Raw | ConvertFrom-Json
$pass=(Test-DMVGeometryMeasurements $dims $regions) -and ($body.source_scene_sha256 -eq $sourceHash) -and ($contacts.source_sha256 -eq $sourceHash) -and ($body.strict_crossings_over_0_05_mm -eq 0) -and ($body.boundary_edges -eq 0) -and ($body.nonmanifold_edges_over_two_faces -eq 0) -and ($contacts.status -eq 'PASS') -and ((Get-FileHash -LiteralPath $ScenePath -Algorithm SHA256).Hash -eq $sourceHash)
[ordered]@{source_sha256=$sourceHash;body_geometry_gates_pass=$pass;blender_jobs_launched=(2+[int](-not $reuseExport));scope='Actual Body measurements, regions, skin surface and closed lashes only; garment/hair and visual acceptance excluded';goal_achieved=$false} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $OutDirectory 'validation_report.json') -Encoding UTF8
if (-not $pass) { throw 'Changed Body did not pass required independent gates' }
