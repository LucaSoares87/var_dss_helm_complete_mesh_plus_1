param([Parameter(Mandatory=$true)][int]$Weight, [string]$Namespace="var-default")
helm upgrade --install var-dss charts/var-dss -n $Namespace --set mesh.traffic.canaryWeightPredict=$Weight
