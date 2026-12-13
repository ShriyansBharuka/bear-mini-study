# Results (weak = Scorecard below 4.0)

Data: deps.dev v3 API, collected 2026-12-12T11:39:12+00:00.

## Advisories by Scorecard group (unique package versions)

| group | versions | with >=1 advisory | rate |
|---|---|---|---|
| weak | 0 | 0 | None |
| ok | 52 | 0 | 0.0 |
| unknown | 12 | 0 | 0.0 |

## Per root

| root | own score | deps | weak | ok | unknown | deps with advisory |
|---|---|---|---|---|---|---|
| fastapi==0.168.0 | None | 0 | 0 | 0 | 0 | 0 |
| flask==3.1.3 | 7.1 | 6 | 0 | 5 | 1 | 0 |
| django==6.1.4 | 6.7 | 2 | 0 | 2 | 0 | 0 |
| requests==2.34.2 | 8.2 | 4 | 0 | 3 | 1 | 0 |
| httpx==1.0.0.dev6 | None | 2 | 0 | 2 | 0 | 0 |
| pydantic==2.14.4 | 6.8 | 4 | 0 | 3 | 1 | 0 |
| uvicorn==0.56.0 | None | 2 | 0 | 2 | 0 | 0 |
| pymongo==4.20.3 | 6.6 | 1 | 0 | 1 | 0 | 0 |
| pandas==3.1.2 | 7.1 | 3 | 0 | 3 | 0 | 0 |
| scrapy==2.20.0 | 7.3 | 47 | 0 | 37 | 10 | 0 |

## Well-scored roots (>= 7) with at least one weak dependency

None.

## Weak packages shared by the most roots

| package | roots |
|---|---|

## Scorecard checks most often below 5 (per repository)

| check | repos below 5 | repos scored |
|---|---|---|
| CII-Best-Practices | 49 | 52 |
| Branch-Protection | 23 | 26 |
| SAST | 38 | 52 |
| Signed-Releases | 10 | 18 |
| Pinned-Dependencies | 28 | 51 |
| Code-Review | 24 | 50 |
| Fuzzing | 24 | 52 |
| Token-Permissions | 23 | 51 |
| Security-Policy | 17 | 52 |
| Maintained | 14 | 52 |
| Binary-Artifacts | 1 | 52 |
| Dangerous-Workflow | 0 | 51 |
| License | 0 | 52 |
| Packaging | 0 | 33 |
