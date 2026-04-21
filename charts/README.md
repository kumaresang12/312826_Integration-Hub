# Helm Install

These charts are intended to be installed manually from the `charts` folder.

## Azure OpenAI credential for dev01

Do not put the Azure OpenAI API key in the values files.

Create a Kubernetes secret in `integration-hub` namespace and let the charts load it with `envFrom.secretRef`.

```powershell
kubectl create namespace integration-hub --dry-run=client -o yaml | kubectl apply -f -
kubectl create secret generic azure-openai-creds \
  -n integration-hub \
  --from-literal=AZURE_OPENAI_API_KEY="<AZURE_OPENAI_API_KEY>" \
  --dry-run=client -o yaml | kubectl apply -f -
```

Or directly:

```powershell
kubectl create secret generic azure-openai-creds `
  -n integration-hub `
  --from-literal=AZURE_OPENAI_API_KEY="<AZURE_OPENAI_API_KEY>"
```

If the secret already exists and you want to rotate the key, rerun the same command with the new value.

**Verify the secret exists:**

```powershell
kubectl get secrets -n integration-hub | findstr azure-openai-creds
```

## Docker pull secret

`regcred` must exist before installing the chart images from ACR.

Example:

```powershell
kubectl create secret docker-registry regcred \
  --docker-server=aiindevops.azurecr.io \
  --docker-username=aiindevops \
  --docker-password="<ACR_PASSWORD>" \
  -n integration-hub
```

## Install and uninstall

Run these commands from the `charts` folder.

```powershell
helm uninstall brdanalyzer -n integration-hub --wait --timeout 5m --ignore-not-found=true
helm uninstall apigenagent -n integration-hub --wait --timeout 5m --ignore-not-found=true

cd apigenagent
helm install apigenagent ./ -f apigenagent-values.yaml -n integration-hub
```

To install BRD Analyzer manually from its own chart folder:

```powershell
cd ../brdanalyzer
helm install brdanalyzer ./ -f brdanalyzerapi-values.yaml -n integration-hub
```

## Testing the secrets work

After deployment, verify that the Azure OpenAI credentials are correctly injected into the pod:

**1. Check pod environment variables:**

```powershell
# Get the pod name
$pod = kubectl get pods -n integration-hub -l app=apigenagent -o jsonpath='{.items[0].metadata.name}'

# Check if AZURE_OPENAI_API_KEY is set in the pod
kubectl exec -it $pod -n integration-hub -- env | findstr AZURE_OPENAI_API_KEY
```

**2. View pod logs for startup errors:**

```powershell
kubectl logs -n integration-hub -l app=apigenagent --tail=50
```

**3. Describe the pod to check for mount/secret errors:**

```powershell
$pod = kubectl get pods -n integration-hub -l app=apigenagent -o jsonpath='{.items[0].metadata.name}'
kubectl describe pod $pod -n integration-hub
```

**4. Verify secret reference in pod spec:**

```powershell
$pod = kubectl get pods -n integration-hub -l app=apigenagent -o jsonpath='{.items[0].metadata.name}'
kubectl get pod $pod -n integration-hub -o yaml | grep -A 5 "secretRef"
```

**5. Verify the secret is mounted correctly:**

```powershell
kubectl get secret azure-openai-creds -n integration-hub -o yaml
```