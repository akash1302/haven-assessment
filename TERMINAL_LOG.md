# TERMINAL_LOG

Output of `kubectl -n haven describe pod -l app=photo-api` before and after the B0 fixes.

## Before fixes

Original `k8s/` applied unchanged on a fresh `kind` cluster (`haven`), about 50s after apply.

```
$ kubectl -n haven describe pod -l app=photo-api
Name:             photo-api-79bbb4455c-9gk7s
Namespace:        haven
Priority:         0
Service Account:  photo-api
Node:             haven-control-plane/172.18.0.2
Start Time:       Tue, 08 Dec 2026 08:37:03 +0530
Labels:           app=photo-api
                  pod-template-hash=79bbb4455c
Annotations:      <none>
Status:           Running
IP:               10.244.0.5
IPs:
  IP:           10.244.0.5
Controlled By:  ReplicaSet/photo-api-79bbb4455c
Containers:
  photo-api:
    Container ID:   containerd://24ddfbd6a001659f0502c544b52be8b4460714bff3f1c7c087c1427a4952d627
    Image:          haven/photo-api:dev
    Image ID:       docker.io/library/import-2026-12-08@sha256:c5bdee7ae4ab9be48c39659e4372bfa16b9906b144224c6d981b0b687834a678
    Port:           8080/TCP
    Host Port:      0/TCP
    State:          Running
      Started:      Tue, 08 Dec 2026 08:37:05 +0530
    Ready:          False
    Restart Count:  0
    Liveness:       http-get http://:8080/health delay=5s timeout=1s period=5s successThreshold=1 failureThreshold=3
    Readiness:      http-get http://:8080/health delay=0s timeout=1s period=5s successThreshold=1 failureThreshold=3
    Environment:    <none>
    Mounts:
      /var/run/secrets/kubernetes.io/serviceaccount from kube-api-access-6vtjr (ro)
Conditions:
  Type                        Status
  PodReadyToStartContainers   True 
  Initialized                 True 
  Ready                       False 
  ContainersReady             False 
  PodScheduled                True 
Volumes:
  kube-api-access-6vtjr:
    Type:                    Projected (a volume that contains injected data from multiple sources)
    TokenExpirationSeconds:  3607
    ConfigMapName:           kube-root-ca.crt
    Optional:                false
    DownwardAPI:             true
QoS Class:                   BestEffort
Node-Selectors:              <none>
Tolerations:                 node.kubernetes.io/not-ready:NoExecute op=Exists for 300s
                             node.kubernetes.io/unreachable:NoExecute op=Exists for 300s
Events:
  Type     Reason     Age                From               Message
  ----     ------     ----               ----               -------
  Normal   Scheduled  51s                default-scheduler  Successfully assigned haven/photo-api-79bbb4455c-9gk7s to haven-control-plane
  Normal   Pulled     50s                kubelet            spec.containers{photo-api}: Container image "haven/photo-api:dev" already present on machine and can be accessed by the pod
  Normal   Created    50s                kubelet            spec.containers{photo-api}: Container created
  Normal   Started    49s                kubelet            spec.containers{photo-api}: Container started
  Warning  Unhealthy  49s                kubelet            spec.containers{photo-api}: Readiness probe failed: Get "http://10.244.0.5:8080/health": dial tcp 10.244.0.5:8080: connect: connection refused
  Warning  Unhealthy  30s (x3 over 40s)  kubelet            spec.containers{photo-api}: Liveness probe failed: HTTP probe failed with statuscode: 404
  Normal   Killing    30s                kubelet            spec.containers{photo-api}: Container photo-api failed liveness probe, will be restarted
  Warning  Unhealthy  0s (x12 over 48s)  kubelet            spec.containers{photo-api}: Readiness probe failed: HTTP probe failed with statuscode: 404
```

## After fixes

Fixed `k8s/` applied on a fresh `kind` cluster via `./scripts/verify_b0.sh` (exit 0, `B0 OK (restarts: 0)`).

```
$ kubectl -n haven get pods
NAME                         READY   STATUS    RESTARTS   AGE
photo-api-55fcf8c694-tv6dq   1/1     Running   0          19s

$ kubectl -n haven describe pod -l app=photo-api
Name:             photo-api-55fcf8c694-tv6dq
Namespace:        haven
Priority:         0
Service Account:  photo-api
Node:             haven-control-plane/172.18.0.2
Start Time:       Tue, 08 Dec 2026 08:42:00 +0530
Labels:           app=photo-api
                  pod-template-hash=55fcf8c694
Annotations:      <none>
Status:           Running
IP:               10.244.0.5
IPs:
  IP:           10.244.0.5
Controlled By:  ReplicaSet/photo-api-55fcf8c694
Containers:
  photo-api:
    Container ID:   containerd://7d096b984db85c694df853f9c2002df9f1250ee5560321555a830d3dc0943b02
    Image:          haven/photo-api:dev
    Image ID:       docker.io/library/import-2026-12-08@sha256:b972dc0ca78f0d3cdb49e86bd255b7b2fe8eb5208a1a9d95739c39d9d9556e31
    Port:           8080/TCP
    Host Port:      0/TCP
    State:          Running
      Started:      Tue, 08 Dec 2026 08:42:01 +0530
    Ready:          True
    Restart Count:  0
    Liveness:       http-get http://:8080/healthz delay=5s timeout=1s period=5s successThreshold=1 failureThreshold=3
    Readiness:      http-get http://:8080/ready delay=0s timeout=1s period=5s successThreshold=1 failureThreshold=3
    Environment:    <none>
    Mounts:
      /var/run/secrets/kubernetes.io/serviceaccount from kube-api-access-4knh2 (ro)
Conditions:
  Type                        Status
  PodReadyToStartContainers   True 
  Initialized                 True 
  Ready                       True 
  ContainersReady             True 
  PodScheduled                True 
Volumes:
  kube-api-access-4knh2:
    Type:                    Projected (a volume that contains injected data from multiple sources)
    TokenExpirationSeconds:  3607
    ConfigMapName:           kube-root-ca.crt
    Optional:                false
    DownwardAPI:             true
QoS Class:                   BestEffort
Node-Selectors:              <none>
Tolerations:                 node.kubernetes.io/not-ready:NoExecute op=Exists for 300s
                             node.kubernetes.io/unreachable:NoExecute op=Exists for 300s
Events:
  Type     Reason     Age                From               Message
  ----     ------     ----               ----               -------
  Normal   Scheduled  19s                default-scheduler  Successfully assigned haven/photo-api-55fcf8c694-tv6dq to haven-control-plane
  Normal   Pulled     18s                kubelet            spec.containers{photo-api}: Container image "haven/photo-api:dev" already present on machine and can be accessed by the pod
  Normal   Created    18s                kubelet            spec.containers{photo-api}: Container created
  Normal   Started    18s                kubelet            spec.containers{photo-api}: Container started
  Warning  Unhealthy  18s (x2 over 18s)  kubelet            spec.containers{photo-api}: Readiness probe failed: Get "http://10.244.0.5:8080/ready": dial tcp 10.244.0.5:8080: connect: connection refused
```

The single readiness failure at 18s is the first probe firing before the HTTP server was listening; the pod went Ready on the next probe. Request through the Service:

```
$ kubectl -n haven port-forward svc/photo-api 18080:80 & curl http://127.0.0.1:18080/
{"service": "photo-api", "config": {"max_upload_mb": "25", "region": "us-east-1"}}
```
