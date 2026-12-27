# B3-1 · Hello, Cloud

[전체 미션](../../README.md) · **진행 중**

| 항목 | 안내 |
| --- | --- |
| 소스 | [검증 스크립트](scripts/verify.sh) · [구성도](docs/architecture.png) |
| 실행 | [발표용 HTML](docs/presentation.html)을 내려받아 브라우저에서 엽니다. |
| 검증 | [배포 기록](docs/presentation.md) · [검증 로그](docs/evidence/) · [점검표](docs/final-audit.md) |

## 배포와 검증

AWS 서울 리전의 VPC와 EC2에 Nginx를 구성하고 외부에서 `GET /health`의 응답을 확인했습니다.

- [배포 당시 환경과 응답 화면](deployment.md)
- [문제 해결 기록](docs/troubleshooting.md)
- [자원 정리 체크리스트](docs/cleanup-checklist.md)

기록에 있는 주소는 실습 당시의 IP입니다. 스크립트를 실행하기 전에 현재 본인이 관리하는 서버의 주소와 키 경로를 확인하세요.
