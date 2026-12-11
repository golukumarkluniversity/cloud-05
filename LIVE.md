# Run CLOUD-05 on Kubernetes

Use this directory as the Git repository root. The GitHub Actions workflow builds, tests and scans the image. On a push to main it publishes to GitHub Container Registry and commits the resulting image digest to deploy/values.yaml. Allow Actions to write repository contents and packages. Use a registry package the cluster can pull and a repository Argo CD can read. Configure credentials in the cluster for private resources.

Start Docker Desktop with Kubernetes enabled. Verify the node is Ready with `kubectl --context docker-desktop get nodes`. Install Argo CD and Argo Rollouts in that cluster, then run `.\connect.ps1 -Repository https://github.com/OWNER/REPO.git` after the first successful CI publish. The chart installs Prometheus and the HTTP probe exporter alongside the application.

Wait for the first healthy revision. Run `kubectl --context docker-desktop -n cloud-05 port-forward svc/active 8096:80` and open http://localhost:8096. For a healthy upgrade, change release in deploy/values.yaml and commit it. For a failing upgrade, change release again and set fault to "1". Watch `kubectl --context docker-desktop -n cloud-05 get rollout,analysisrun -w`. Preview probes should see HTTP 503 and abort promotion while the active service keeps serving the previous revision. Revert the faulty values in Git to restore the desired state.

The first revision has no prior stable version. Always start with fault set to "0". Record actual AnalysisRun outcomes and timestamps before reporting deployment or recovery results.
