import json
import random
from typing import Optional
from pathlib import Path
from typing import Any

STATE_FILE = Path("state.json")


class Quiz:
    """개별 퀴즈 한 문제를 표현하는 클래스."""

    def __init__(self, question: str, choices: list[str], answer: int):
        self.question = question
        self.choices = choices
        self.answer = answer

    def display(self, number: int) -> None:
        """퀴즈 문제와 4개의 선택지를 화면에 출력한다."""
        print("-" * 40)
        print(f"[문제 {number}]")
        print(self.question)
        print()
        for index, choice in enumerate(self.choices, start=1):
            print(f"{index}. {choice}")

    def is_correct(self, user_answer: int) -> bool:
        """사용자가 입력한 정답 번호가 실제 정답과 같은지 확인한다."""
        return user_answer == self.answer

    def to_dict(self) -> dict[str, Any]:
        """Quiz 객체를 JSON 저장이 가능한 dict 형태로 바꾼다."""
        return {
            "question": self.question,
            "choices": self.choices,
            "answer": self.answer,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Quiz":
        """dict 데이터를 Quiz 객체로 바꾼다."""
        question = str(data["question"])
        choices = list(data["choices"])
        answer = int(data["answer"])
        return cls(question, choices, answer)


class QuizGame:
    """퀴즈 게임 전체 흐름, 점수, 파일 저장을 관리하는 클래스."""

    def __init__(self):
        self.quizzes: list[Quiz] = []
        self.best_score: int = 0
        self.best_total: int = 0
        self.load_state()

    def default_quizzes(self) -> list[Quiz]:
        """첫 실행 또는 파일 오류 시 사용할 기본 퀴즈 목록을 만든다."""
        return [
            Quiz(
                "Python에서 문자열을 표현할 때 사용하는 자료형은?",
                ["int", "str", "bool", "list"],
                2,
            ),
            Quiz(
                "Git에서 변경 내용을 기록하는 명령어는?",
                ["git add", "git commit", "git push", "git clone"],
                2,
            ),
            Quiz(
                "Python에서 조건문을 작성할 때 사용하는 키워드가 아닌 것은?",
                ["if", "elif", "else", "repeat"],
                4,
            ),
            Quiz(
                "JSON 파일의 일반적인 확장자는?",
                [".py", ".txt", ".json", ".git"],
                3,
            ),
            Quiz(
                "클래스 안에서 객체 자기 자신을 가리키는 이름으로 자주 쓰이는 것은?",
                ["self", "this", "me", "object"],
                1,
            ),
        ]

    def load_state(self) -> None:
        """state.json에서 퀴즈와 최고 점수를 불러온다."""
        if not STATE_FILE.exists():
            self.quizzes = self.default_quizzes()
            self.best_score = 0
            self.best_total = 0
            self.save_state()
            print("📂 state.json이 없어 기본 퀴즈 데이터로 시작합니다.")
            return

        try:
            with STATE_FILE.open("r", encoding="utf-8") as file:
                data = json.load(file)

            quizzes_data = data.get("quizzes", [])
            self.quizzes = [Quiz.from_dict(item) for item in quizzes_data]
            self.best_score = int(data.get("best_score", 0))
            self.best_total = int(data.get("best_total", 0))
            print(
                f"📂 저장된 데이터를 불러왔습니다. "
                f"(퀴즈 {len(self.quizzes)}개, 최고점수 {self.best_score}점)"
            )
        except (json.JSONDecodeError, KeyError, TypeError, ValueError, OSError) as error:
            print(f"⚠️ 데이터 파일을 읽는 중 문제가 발생했습니다: {error}")
            print("⚠️ 기본 퀴즈 데이터로 복구합니다.")
            self.quizzes = self.default_quizzes()
            self.best_score = 0
            self.best_total = 0
            self.save_state()

    def save_state(self) -> None:
        """현재 퀴즈 목록과 최고 점수를 state.json에 저장한다."""
        data = {
            "quizzes": [quiz.to_dict() for quiz in self.quizzes],
            "best_score": self.best_score,
            "best_total": self.best_total,
        }
        try:
            with STATE_FILE.open("w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=4)
        except OSError as error:
            print(f"⚠️ 데이터를 저장하지 못했습니다: {error}")

    def read_number(self, prompt: str, minimum: int, maximum: int) -> Optional[int]:
        """숫자 입력을 받고 공백, 빈 입력, 범위 오류, 변환 오류를 처리한다."""
        while True:
            try:
                raw_value = input(prompt).strip()
            except KeyboardInterrupt:
                print("\n⚠️ Ctrl+C가 입력되어 안전하게 종료합니다.")
                self.save_state()
                return None
            except EOFError:
                print("\n⚠️ 입력 스트림이 종료되어 안전하게 종료합니다.")
                self.save_state()
                return None

            if raw_value == "":
                print(f"⚠️ 빈 입력입니다. {minimum}-{maximum} 사이의 숫자를 입력하세요.")
                continue

            try:
                number = int(raw_value)
            except ValueError:
                print(f"⚠️ 잘못된 입력입니다. {minimum}-{maximum} 사이의 숫자를 입력하세요.")
                continue

            if number < minimum or number > maximum:
                print(f"⚠️ 범위를 벗어났습니다. {minimum}-{maximum} 사이의 숫자를 입력하세요.")
                continue

            return number

    def read_text(self, prompt: str) -> str | None:
        """빈 문자열을 허용하지 않는 텍스트 입력을 처리한다."""
        while True:
            try:
                value = input(prompt).strip()
            except KeyboardInterrupt:
                print("\n⚠️ Ctrl+C가 입력되어 안전하게 종료합니다.")
                self.save_state()
                return None
            except EOFError:
                print("\n⚠️ 입력 스트림이 종료되어 안전하게 종료합니다.")
                self.save_state()
                return None

            if value == "":
                print("⚠️ 빈 입력은 사용할 수 없습니다. 다시 입력하세요.")
                continue

            return value

    def show_menu(self) -> None:
        """메인 메뉴를 출력한다."""
        print("=" * 40)
        print("        🎯 나만의 Python 퀴즈 게임 🎯")
        print("=" * 40)
        print("1. 퀴즈 풀기")
        print("2. 퀴즈 추가")
        print("3. 퀴즈 목록")
        print("4. 점수 확인")
        print("5. 종료")
        print("=" * 40)

    def play_quiz(self) -> None:
        """저장된 퀴즈를 출제하고 점수를 계산한다."""
        if not self.quizzes:
            print("⚠️ 등록된 퀴즈가 없습니다. 먼저 퀴즈를 추가하세요.")
            return

        quiz_list = self.quizzes[:]
        random.shuffle(quiz_list)

        print(f"\n📝 퀴즈를 시작합니다! (총 {len(quiz_list)}문제)")
        score = 0

        for index, quiz in enumerate(quiz_list, start=1):
            quiz.display(index)
            user_answer = self.read_number("정답 입력 (1-4): ", 1, 4)
            if user_answer is None:
                return

            if quiz.is_correct(user_answer):
                print("✅ 정답입니다!\n")
                score += 1
            else:
                print(f"❌ 오답입니다. 정답은 {quiz.answer}번입니다.\n")

        percent = int((score / len(quiz_list)) * 100)
        print("=" * 40)
        print(f"🏆 결과: {len(quiz_list)}문제 중 {score}문제 정답! ({percent}점)")

        if score > self.best_score:
            self.best_score = score
            self.best_total = len(quiz_list)
            self.save_state()
            print("🎉 새로운 최고 점수입니다!")
        else:
            print("📌 최고 점수는 유지됩니다.")
        print("=" * 40)

    def add_quiz(self) -> None:
        """사용자 입력으로 새로운 퀴즈를 추가하고 파일에 저장한다."""
        print("\n📌 새로운 퀴즈를 추가합니다.")
        question = self.read_text("문제를 입력하세요: ")
        if question is None:
            return

        choices = []
        for index in range(1, 5):
            choice = self.read_text(f"선택지 {index}: ")
            if choice is None:
                return
            choices.append(choice)

        answer = self.read_number("정답 번호 (1-4): ", 1, 4)
        if answer is None:
            return

        self.quizzes.append(Quiz(question, choices, answer))
        self.save_state()
        print("✅ 퀴즈가 추가되었습니다!")

    def list_quizzes(self) -> None:
        """등록된 퀴즈 목록을 출력한다."""
        if not self.quizzes:
            print("⚠️ 등록된 퀴즈가 없습니다.")
            return

        print(f"\n📋 등록된 퀴즈 목록 (총 {len(self.quizzes)}개)")
        print("-" * 40)
        for index, quiz in enumerate(self.quizzes, start=1):
            print(f"[{index}] {quiz.question}")
        print("-" * 40)

    def show_score(self) -> None:
        """현재 최고 점수를 출력한다."""
        if self.best_total == 0:
            print("🏆 아직 퀴즈를 푼 기록이 없습니다.")
            return

        percent = int((self.best_score / self.best_total) * 100)
        print(f"🏆 최고 점수: {percent}점 ({self.best_total}문제 중 {self.best_score}문제 정답)")

    def run(self) -> None:
        """프로그램 메인 반복문을 실행한다."""
        while True:
            self.show_menu()
            menu = self.read_number("선택: ", 1, 5)
            if menu is None:
                break

            if menu == 1:
                self.play_quiz()
            elif menu == 2:
                self.add_quiz()
            elif menu == 3:
                self.list_quizzes()
            elif menu == 4:
                self.show_score()
            elif menu == 5:
                self.save_state()
                print("👋 프로그램을 종료합니다.")
                break


if __name__ == "__main__":
    game = QuizGame()
    game.run()
