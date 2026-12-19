# Windows entry point. The selected action is the only argument sent to Bash.
param([ValidateSet('dev','build','preview','verify','publish')][string]$Action='build')
$ErrorActionPreference='Stop'
$distribution='Ubuntu'
$localFile=Join-Path $PSScriptRoot '.env.local'
if(Test-Path -LiteralPath $localFile){
    foreach($line in [System.IO.File]::ReadLines($localFile)){
        if($line -match '^WSL_DISTRO=([\w.-]+)$'){$distribution=$Matches[1];break}
    }
}
& wsl.exe -d $distribution --cd $PSScriptRoot -e bash tools/studio.sh $Action
if($LASTEXITCODE -ne 0){throw "White Studio $Action failed (exit $LASTEXITCODE)"}
