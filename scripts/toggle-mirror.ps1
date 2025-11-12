param([Parameter(Mandatory=$true)][bool]$Enable, [string]$Namespace="var-default")
$val = if ($Enable) { "true" } else { "false" }
helm upgrade --install var-dss charts/var-dss -n $Namespace --set mesh.traffic.mirrorPredict=$val
