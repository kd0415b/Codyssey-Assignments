# Git Workflow Commands - CODYSSEY Mission 2

> 아래는 독립 저장소를 가정한 초기 실습 예시입니다. 통합 저장소에서는 기존 origin을 유지하세요.

현재 퀴즈 게임 실행 방법

```bash
git clone https://github.com/kd0415b/Codyssey-Assignments.git
cd "Codyssey-Assignments/00_입학 연수 과정/Codyssey_E1-2"
python3 main.py
```

## 0. GitHub에서 새 저장소 만들기

GitHub에서 새 저장소를 만듭니다.

추천 저장소 이름:

```text
codyssey_mission2_quiz_game
```

## 1. 로컬 저장소 초기화

```bash
git init
```

의미: 현재 폴더를 Git이 추적하는 저장소로 만듭니다.
사용 시점: 프로젝트를 처음 시작할 때 사용합니다.
작동 방식: 현재 폴더 안에 숨김 폴더 `.git`을 만들고 변경 이력을 기록할 준비를 합니다.

```bash
git branch -M main
```

의미: 현재 브랜치 이름을 `main`으로 바꿉니다.
사용 시점: GitHub 기본 브랜치 이름과 맞출 때 사용합니다.
작동 방식: 현재 브랜치 이름만 변경합니다.

## 2. 첫 커밋과 push

```bash
git add .
```

의미: 현재 폴더의 변경 파일을 커밋 준비 상태로 올립니다.
사용 시점: 커밋하기 전에 사용합니다.
작동 방식: Git의 staging area에 파일을 등록합니다.

```bash
git commit -m "Init: 프로젝트 기본 파일 추가"
```

의미: 준비된 변경 내용을 하나의 기록으로 저장합니다.
사용 시점: 의미 있는 작업 단위가 끝났을 때 사용합니다.
작동 방식: 현재 변경 스냅샷을 Git 이력에 남깁니다.

```bash
git remote add origin https://github.com/kd0415b/codyssey_mission2_quiz_game.git
```

의미: 로컬 저장소와 GitHub 원격 저장소를 연결합니다.
사용 시점: 처음 push하기 전에 한 번 사용합니다.
작동 방식: `origin`이라는 이름으로 GitHub 주소를 저장합니다.

```bash
git push -u origin main
```

의미: 로컬 main 브랜치의 커밋을 GitHub에 업로드합니다.
사용 시점: 로컬 작업을 GitHub에 올릴 때 사용합니다.
작동 방식: 로컬 커밋을 원격 저장소로 전송하고 추적 관계를 설정합니다.

## 3. 권장 커밋 순서 10개 이상

아래처럼 기능 단위로 커밋하면 됩니다.

```bash
git add .
git commit -m "Init: 프로젝트 기본 파일 추가"

git add .
git commit -m "Feat: 메뉴 출력 기능 구현"

git add .
git commit -m "Feat: Quiz 클래스 추가"

git add .
git commit -m "Data: Python Git 기본 퀴즈 5개 추가"

git checkout -b feature/play-quiz
```

의미: `feature/play-quiz` 브랜치를 새로 만들고 그 브랜치로 이동합니다.
사용 시점: main과 분리해서 기능을 개발할 때 사용합니다.
작동 방식: 현재 커밋을 기준으로 새 작업 라인을 만듭니다.

```bash
git add .
git commit -m "Feat: 퀴즈 풀기 기능 구현"

git checkout main
```

의미: main 브랜치로 이동합니다.
사용 시점: 기능 브랜치 작업을 끝내고 병합 준비를 할 때 사용합니다.
작동 방식: 작업 위치를 main 브랜치로 바꿉니다.

```bash
git merge feature/play-quiz
```

의미: feature/play-quiz 브랜치의 변경 내용을 main에 합칩니다.
사용 시점: 기능 개발을 완료한 뒤 main에 반영할 때 사용합니다.
작동 방식: 두 브랜치의 변경 이력을 하나로 합칩니다.

```bash
git add .
git commit -m "Feat: 퀴즈 추가 기능 구현"

git add .
git commit -m "Feat: 퀴즈 목록 기능 구현"

git add .
git commit -m "Feat: 최고 점수 저장 기능 구현"

git add .
git commit -m "Feat: state.json 파일 입출력 구현"

git add .
git commit -m "Fix: 잘못된 입력과 강제 종료 예외 처리"

git add .
git commit -m "Refactor: QuizGame 클래스 책임 정리"

git add .
git commit -m "Docs: README 제출 항목 정리"

git push origin main
```

## 4. clone 실습

개발이 끝난 뒤 바탕화면이나 다른 폴더에서 실행합니다.

```bash
cd ~/Desktop
```

의미: 바탕화면 폴더로 이동합니다.
사용 시점: 기존 프로젝트 폴더와 다른 위치에서 clone 실습을 할 때 사용합니다.
작동 방식: 터미널의 현재 작업 위치를 변경합니다.

```bash
git clone https://github.com/kd0415b/codyssey_mission2_quiz_game.git codyssey_mission2_clone
```

의미: GitHub 저장소를 새 로컬 폴더로 복제합니다.
사용 시점: 원격 저장소를 다른 컴퓨터나 다른 폴더에 가져올 때 사용합니다.
작동 방식: GitHub의 파일과 커밋 이력을 통째로 내려받습니다.

```bash
cd codyssey_mission2_clone
```

의미: clone으로 만든 폴더 안으로 이동합니다.
사용 시점: 복제한 저장소에서 작업할 때 사용합니다.
작동 방식: 터미널의 현재 위치를 해당 폴더로 변경합니다.

```bash
echo "clone 실습 후 README 한 줄 추가" >> README.md
```

의미: README.md 파일 맨 아래에 한 줄을 추가합니다.
사용 시점: clone한 저장소에서 간단한 변경을 만들 때 사용합니다.
작동 방식: `>>`가 기존 파일 끝에 텍스트를 덧붙입니다.

```bash
git add README.md
git commit -m "Docs: clone 실습 내용 추가"
git push origin main
```

의미: clone한 저장소의 변경 내용을 커밋하고 GitHub로 업로드합니다.
사용 시점: clone 폴더에서 변경한 내용을 원격 저장소에 반영할 때 사용합니다.
작동 방식: README 변경 이력을 만들고 GitHub에 전송합니다.

## 5. pull 실습

기존 원래 작업 폴더로 돌아와서 실행합니다.

```bash
cd ~/codyssey_mission2_quiz_game
```

의미: 원래 작업하던 프로젝트 폴더로 이동합니다.
사용 시점: clone 폴더에서 push한 내용을 기존 폴더로 가져오기 전에 사용합니다.
작동 방식: 터미널의 현재 위치를 기존 프로젝트 폴더로 변경합니다.

```bash
git pull origin main
```

의미: GitHub의 최신 변경 내용을 현재 로컬 저장소로 가져옵니다.
사용 시점: 다른 폴더나 다른 사람이 push한 내용을 내 작업 폴더에 반영할 때 사용합니다.
작동 방식: 원격 저장소의 최신 커밋을 내려받고 현재 브랜치에 합칩니다.

```bash
cat README.md | tail
```

의미: README.md 마지막 부분을 확인합니다.
사용 시점: pull 받은 내용이 반영됐는지 확인할 때 사용합니다.
작동 방식: `cat`으로 파일 내용을 출력하고 `tail`로 마지막 줄만 보여줍니다.

## 6. 제출용 로그 확인

```bash
git log --oneline --graph --all
```

의미: 커밋 이력을 한 줄 그래프 형태로 보여줍니다.
사용 시점: 제출용 캡처를 찍을 때 사용합니다.
작동 방식: 브랜치와 병합 기록을 그래프로 시각화합니다.
