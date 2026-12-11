param([Parameter(Mandatory)][uri]$Repository)
$ErrorActionPreference = 'Stop'
if ($Repository.Scheme -ne 'https') { throw 'Supply the HTTPS Git repository URL.' }
@"
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: cloud-05
  namespace: argocd
spec:
  project: default
  source:
    repoURL: "$($Repository.AbsoluteUri)"
    targetRevision: main
    path: deploy
  destination:
    server: https://kubernetes.default.svc
    namespace: cloud-05
  ignoreDifferences:
    - group: ""
      kind: Service
      jqPathExpressions: ['.spec.selector."rollouts-pod-template-hash"']
  syncPolicy:
    automated: {prune: true, selfHeal: true}
    syncOptions: [CreateNamespace=true, RespectIgnoreDifferences=true]
"@ | kubectl --context docker-desktop apply -f -
exit $LASTEXITCODE
