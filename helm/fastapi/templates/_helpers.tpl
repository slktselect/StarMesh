{{- define "fastapi-platform.name" -}}
{{- .Chart.Name -}}
{{- end -}}

{{- define "fastapi-platform.fullname" -}}
{{- printf "%s-%s" (include "fastapi-platform.name" .) .Release.Name | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "fastapi-platform.labels" -}}
app.kubernetes.io/name: {{ include "fastapi-platform.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Chart.AppVersion }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end -}}

{{- define "fastapi-platform.selectorLabels" -}}
app.kubernetes.io/name: {{ include "fastapi-platform.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}

