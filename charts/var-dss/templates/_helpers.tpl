{{- define "vardss.labels" -}}
app.kubernetes.io/name: var-dss
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/managed-by: Helm
app.kubernetes.io/part-of: var-dss
app.kubernetes.io/version: {{ .Chart.AppVersion }}
stadium: {{ .Values.global.stadium | quote }}
{{- end -}}

{{- define "vardss.vault.annotations" -}}
{{- if .Values.vault.enabled }}
vault.hashicorp.com/agent-inject: "true"
vault.hashicorp.com/role: "{{ .Values.vault.role }}"
vault.hashicorp.com/agent-inject-secret-env: "{{ .Values.vault.path }}"
vault.hashicorp.com/agent-inject-template-env: |
  {{`{{- with secret "`}}{{ .Values.vault.path }}{{`" -}}`}}
  {{`DB_URL={{ .Data.data.DB_URL }}` }}
  {{`AWS_ACCESS_KEY_ID={{ .Data.data.AWS_ACCESS_KEY_ID }}` }}
  {{`AWS_SECRET_ACCESS_KEY={{ .Data.data.AWS_SECRET_ACCESS_KEY }}` }}
  {{`REDIS_URL={{ .Data.data.REDIS_URL }}` }}
  {{`MLFLOW_TRACKING_URI={{ .Data.data.MLFLOW_TRACKING_URI }}` }}
  {{`RTSP_CAM07={{ .Data.data.RTSP_CAM07 }}` }}
  {{`RTSP_CAM12={{ .Data.data.RTSP_CAM12 }}` }}
  {{`- end }}`}}
{{- end }}
{{- end -}}
