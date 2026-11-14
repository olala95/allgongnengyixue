# Read-only inspection. Does not install WSL, enable virtualization, or register a Runner.
$ErrorActionPreference = 'Stop'
Write-Host 'READ_ONLY_PREFLIGHT: no configuration changes.'
$os = Get-CimInstance Win32_OperatingSystem
$cpu = @(Get-CimInstance Win32_Processor)
Write-Host ('Windows: ' + $os.Caption + ' build ' + $os.BuildNumber)
Write-Host ('MemoryGB: ' + [math]::Round($os.TotalVisibleMemorySize / 1MB, 1))
Write-Host ('LogicalCPUs: ' + (($cpu | Measure-Object NumberOfLogicalProcessors -Sum).Sum))
Write-Host ('VirtualizationFirmwareEnabled: ' + (($cpu | Select-Object -ExpandProperty VirtualizationFirmwareEnabled) -join ','))
if (Get-Command wsl.exe -ErrorAction SilentlyContinue) {
    Write-Host 'WSL distributions (an installed distribution does not prove Docker is ready):'
    & wsl.exe --list --verbose
} else {
    Write-Host 'WSL_NOT_FOUND'
}
if (Get-Command docker.exe -ErrorAction SilentlyContinue) {
    & docker.exe version --format 'DockerClient={{.Client.Version}} DockerServer={{if .Server}}{{.Server.Version}}{{else}}NOT_RUNNING{{end}}'
} else {
    Write-Host 'DOCKER_CLIENT_NOT_FOUND'
}
Write-Host 'Use a dedicated Ubuntu 22.04/24.04 x64 test guest with Linux Docker for the existing PG16 service-container workflow.'
Write-Host 'Do not configure a Windows-native Runner for this Linux-container workflow.'
