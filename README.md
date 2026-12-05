# CloudSim Lite

A small cloud-native service that **simulates how an autoscaling cloud fleet reacts to changing traffic**.
You submit a simulation job (traffic profile + autoscaling policy) through a REST API or a web page;
the job runs in the background and returns peak instances, average utilization, cost and dropped requests.

Built to practise the building blocks of a cloud simulation platform: object-oriented design, a REST API,
containers, Kubernetes, DynamoDB, CI and shell scripting.

## Architecture

```mermaid
flowchart LR
    UI[Web page<br/>HTML + jQuery] --> API
    CLI[curl / smoke_test.sh] --> API
    subgraph Service [Flask service in Docker / Kubernetes]
        API[REST routes] --> SVC[JobService<br/>thread pool]
        SVC --> SIM[CloudSimulator]
        SVC --> REPO{{JobRepository}}
    end
    REPO --> MEM[(In-memory)]
    REPO --> DDB[(DynamoDB / DynamoDB Local)]
```

| Layer | File | Responsibility |
|---|---|---|
| Models | `app/models.py` | `SimulationParams` (validation), `Job`, `JobStatus` |
| Simulator | `app/simulator.py` | Deterministic autoscaling simulation (scale-out immediate, scale-in gradual) |
| Repository | `app/repository.py` | `JobRepository` interface with in-memory and DynamoDB implementations |
| Service | `app/service.py` | Creates jobs, runs them on a thread pool, records status/errors |
| API | `app/routes.py` | REST endpoints + static page |

The service depends on the `JobRepository` abstraction, so storage can be swapped through the `REPOSITORY` environment variable without touching business logic.

## API

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Liveness/readiness check |
| POST | `/api/jobs` | Submit a simulation (returns `202` and the job) |
| GET | `/api/jobs` | List recent jobs (summary only) |
| GET | `/api/jobs/<id>` | Job status and full result with per-minute timeline |

Example:

```bash
curl -X POST localhost:5000/api/jobs -H 'Content-Type: application/json' \
  -d '{"duration_minutes": 60, "base_load": 100, "peak_load": 450, "max_instances": 10}'
```

Parameters (all optional): `duration_minutes`, `base_load`, `peak_load`, `min_instances`, `max_instances`,
`capacity_per_instance`, `target_utilization`, `cost_per_instance_hour`, `seed`.
Invalid input returns `400` with a message.

## Run it

**Locally (Python 3.10+):**

```bash
./scripts/run_local.sh          # Windows: scripts\run_local.bat
# open http://localhost:5000
./scripts/smoke_test.sh         # in another terminal
```

**Docker Compose (API + DynamoDB Local):**

```bash
docker compose up --build
./scripts/smoke_test.sh
```

**Kubernetes (minikube or kind):**

```bash
./scripts/deploy_k8s.sh
kubectl port-forward svc/cloudsim-api 8080:80
./scripts/smoke_test.sh http://localhost:8080
```

The manifests in `k8s/` include a Deployment (probes, resource limits), Service, ConfigMap,
a HorizontalPodAutoscaler and a DynamoDB Local deployment for development.

**On AWS:** delete `DYNAMODB_ENDPOINT`, `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` from `k8s/configmap.yaml`,
push the image to ECR, update `image:` in `k8s/deployment.yaml`, and give the pods an IAM role
(for example IRSA on EKS) allowed to use DynamoDB (`CreateTable`, `DescribeTable`, `PutItem`, `GetItem`, `Scan`) on the table.

## Tests and CI

```bash
python -m unittest discover -s tests -v
```

GitHub Actions (`.github/workflows/ci.yml`) runs the tests, builds the Docker image and smoke-tests the container on every push and pull request.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `REPOSITORY` | `memory` | `memory` or `dynamodb` |
| `DYNAMODB_TABLE` | `cloudsim-jobs` | Table name (created automatically if missing) |
| `DYNAMODB_ENDPOINT` | unset | Set for DynamoDB Local |
| `AWS_REGION` | `us-east-1` | AWS region |
| `MAX_WORKERS` | `4` | Background worker threads |

## Ideas for next steps

- Move job execution to a queue (SQS) and workers (Lambda or ECS) for true horizontal scaling
- Terraform for the DynamoDB table, ECR repository and EKS cluster
- Metrics endpoint (Prometheus) and a timeline chart in the web page
