from app.models.message import Message
from app.services.message_service import completed_history


def messages(*pairs):
    return [Message(role=role, content=content) for role, content in pairs]


def test_completed_history_leaves_out_unanswered_questions():
    history = completed_history(
        messages(
            ("user", "failed"),
            ("user", "q1"),
            ("assistant", "a1"),
            ("user", "failed again"),
        )
    )

    assert [message.content for message in history] == ["q1", "a1"]


def test_completed_history_keeps_the_latest_20_messages():
    pairs = [
        (role, f"{role} {number}")
        for number in range(15)
        for role in ("user", "assistant")
    ]

    history = completed_history(messages(*pairs))

    assert len(history) == 20
    assert history[0].content == "user 5"
    assert history[-1].content == "assistant 14"
