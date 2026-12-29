# B3-1 · Hello, Cloud

[전체 미션](../../README.md) · 클라우드와 AI API · **진행 중**

**미션 목표**　내가 만든 웹사이트를 인터넷에 올려 누구나 쓰게 하기

AWS 서울 리전에 VPC를 만들고 EC2 한 대에 Nginx를 설치해 웹페이지를 배포했습니다. 페이지에서 **서버 상태 확인**을 누르면 `/health`가 열립니다. 외부에서 이 주소를 호출해 **HTTP 200**과 응답 본문 **`OK`**를 함께 확인했습니다.

[외부 접속 화면](docs/evidence/05-external-health.jpg) · [검증 로그](docs/evidence/verification-20261128-225846.txt) · [구성도](docs/architecture.png) · [발표 자료](docs/presentation.html)

<img src="docs/evidence/06-external-website.jpg" alt="Hello, Cloud 메인 페이지와 서버 상태 확인 버튼" width="560">

## 배포 결과

2026년 11월 28일 22시 58분(KST)에 통신을 검증하고, 다음 날 외부 브라우저에서 [메인 페이지](docs/evidence/06-external-website.jpg)와 [상태 응답](docs/evidence/05-external-health.jpg)을 다시 확인했습니다.

| 확인 위치 | 요청 또는 명령 | 결과 |
| --- | --- | --- |
| 외부 PC | `GET /health` (평가 방식 B) | [HTTP 200, 본문 `OK`](docs/evidence/verification-20261128-225846.txt#L3-L14) |
| SSH 접속 후 | `cloud-init status --wait`, `systemctl is-active nginx` | [초기 설정 완료, Nginx 실행 중](docs/evidence/verification-20261128-225846.txt#L21-L27) |
| EC2 내부 | `GET /`, `GET /health` | [두 요청 모두 HTTP 200](docs/evidence/verification-20261128-225846.txt#L28-L53) |
| EC2에서 외부로 | `curl -I https://example.com` | [HTTP/2 200](docs/evidence/verification-20261128-225846.txt#L55-L70) |

`localhost` 테스트로는 외부 접속 여부를 알 수 없습니다. [Nginx 접근 로그](docs/evidence/verification-20261128-225846.txt#L81-L84)에서 외부 PC와 `127.0.0.1`이 보낸 `/health` 요청이 모두 `200`으로 기록된 것을 확인할 수 있습니다.

## AWS 구성과 접근 권한

외부 방문자가 EC2의 공인 IP로 요청하면 인터넷 게이트웨이를 거쳐 퍼블릭 서브넷의 EC2에 도달합니다. 보안 그룹에서 허용한 HTTP 요청을 Nginx가 받아 웹페이지 또는 상태 응답을 돌려줍니다.

![웹 방문자와 SSH 관리자가 AWS 서울 리전의 EC2에 접속하는 경로](docs/architecture.png)

| 구성 요소 | 실습 설정 | 근거 |
| --- | --- | --- |
| 네트워크 | VPC `10.0.0.0/16` 안에 서브넷 `10.0.1.0/24` 생성 | [VPC와 서브넷](docs/evidence/01-vpc-subnet.jpg) |
| 라우팅 | 서브넷에 연결한 라우팅 테이블의 기본 경로 `0.0.0.0/0`을 인터넷 게이트웨이로 지정 | [라우팅 테이블](docs/evidence/02-public-route.jpg) |
| 서버 | Amazon Linux 2023 · `t3.micro` 1대 · EBS gp3 8 GiB | [EC2와 스토리지](docs/evidence/03-ec2-storage.jpg) |
| 보안 그룹 | 웹 접속용 TCP 80은 모든 IPv4 주소에 허용하고, 관리용 TCP 22는 작업 PC의 공인 IP 한 개(`/32`)로 제한 | [설정 기록](docs/progress-2026-11-28.md) |
| IAM | 실습 계정의 작업 범위를 서울 리전의 EC2·VPC 구성 위주로 제한 | [배포 기록](deployment.md) |

## SSH 첫 접속 오류 해결

[첫 검증](docs/evidence/verification-20261128-225732.txt#L14-L17)에서 웹 서버는 `OK`를 반환했지만 SSH는 `Host key verification failed.`로 종료됐습니다. 스크립트가 처음 보는 서버 키를 등록할 때 확인을 요청하도록 설정돼 있어, 자동 실행 중에는 이 단계에서 멈출 수 있었습니다.

SSH 허용 IP는 그대로 두고 `StrictHostKeyChecking`을 `ask`에서 `accept-new`로 바꿨습니다. [재실행 로그](docs/evidence/verification-20261128-225846.txt#L16-L27)에서 ED25519 호스트 키 등록과 서버 접속을 확인했습니다. 이후에는 `known_hosts`를 유지하고, 이미 등록된 키가 바뀌면 접속을 중단하고 지문을 확인합니다.

[오류 원인과 재발 방지 기록](docs/troubleshooting.md)

## 검증 방법

> 기록과 스크립트에 있는 IP는 실습 당시 주소입니다. 현재 서비스 운영 여부는 확인하지 않았습니다. 재검증할 때는 본인이 관리하는 서버 주소를 사용하세요.

첫 줄에 현재 서버의 공인 IP를 넣고 **외부 PC에서** 실행합니다. 응답 첫 줄에 `200 OK`, 본문에 `OK`가 표시되면 성공입니다.

```bash
HOST="203.0.113.10"  # 예시 주소를 교체하세요
curl -i --max-time 10 "http://${HOST}/health"
```

<details>
<summary>SSH 접속과 서버 내부 검사까지 실행하기</summary>

1. 이 미션 폴더에서 [검증 스크립트](scripts/verify.sh)를 열고 `curl`과 `ssh`에 적힌 IP 두 곳을 모두 변경합니다.
2. Amazon Linux 2023의 `ec2-user`로 접속할 수 있는 개인키를 `.private/codyssey-lab-key.pem`에 두고 권한을 `600`으로 설정합니다. 개인키는 Git에 올리지 않습니다.
3. `bash scripts/verify.sh`를 실행합니다. 결과는 `docs/evidence/verification-날짜-시간.txt`에 저장됩니다.
4. 로그에서 외부와 내부의 `/health`가 모두 `200`과 `OK`를 반환했는지 확인합니다.

</details>

## 동료 평가 자료

[발표용 HTML](docs/presentation.html)을 내려받아 브라우저에서 열고 좌우 방향키로 이동합니다. [발표 대본](docs/presentation.md)과 [동료 평가 가이드](docs/evaluation-guide.md)에서 설계 이유와 장애 점검 순서를 확인할 수 있습니다.

저장소의 [보안 그룹 화면](docs/evidence/04-ec2-security.jpg)에는 인바운드 규칙 일부만 보입니다. 전체 규칙과 IAM 정책 원문은 [점검표](docs/final-audit.md)의 추가 확인 항목입니다. [자원 정리 체크리스트](docs/cleanup-checklist.md)에는 실습 자원별 ID와 삭제 순서를 기록했으며, 삭제 완료 및 잔여 자원 확인 기록은 아직 없습니다.
