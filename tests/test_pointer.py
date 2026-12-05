from pointer import InputState


def test_mouse_starts_centered_and_clamps():
    s = InputState(1920, 1080)
    s.rel(0, 0)
    assert (s.state["x"], s.state["y"]) == (960, 540)
    s.rel(-5000, 5000)
    assert (s.state["x"], s.state["y"]) == (0, 1079)
    s.rel(10000, -10000)
    assert (s.state["x"], s.state["y"]) == (1919, 0)


def test_mouse_flag_follows_last_device_kind():
    s = InputState(1920, 1080)
    s.rel(10, 0)
    assert s.state["mouse"] is True
    s.abs_xy(x=100)
    assert s.state["mouse"] is False
    assert s.state["x"] == 100


def test_abs_does_not_move_mouse_pointer():
    s = InputState(1920, 1080)
    s.rel(100, 0)                      # pointeur souris a 1060
    s.abs_xy(x=10, y=20)               # contact tactile
    s.rel(5, 0)                        # la souris repart de sa propre position
    assert (s.state["x"], s.state["y"]) == (1065, 540)


def test_press_and_release_in_same_batch_keeps_the_tap():
    s = InputState(1920, 1080)
    s.abs_xy(x=300, y=400)
    sent = s.button(True)
    assert sent == []                  # l'appui part en fin de lot (position a jour)
    sent = s.button(False)             # relache avant la fin du lot
    assert [m["down"] for m in sent] == [True, False]
    assert all((m["x"], m["y"]) == (300, 400) for m in sent)
    assert s.flush()["down"] is False


def test_press_sent_by_flush_then_release_alone():
    s = InputState(1920, 1080)
    s.button(True)
    s.abs_xy(x=50, y=60)
    first = s.flush()
    assert first["down"] is True and (first["x"], first["y"]) == (50, 60)
    sent = s.button(False)
    assert [m["down"] for m in sent] == [False]


def test_release_without_press_is_not_a_tap():
    s = InputState(1920, 1080)
    sent = s.button(False)
    assert [m["down"] for m in sent] == [False]


def test_sent_messages_are_copies():
    s = InputState(1920, 1080)
    msg = s.flush()
    s.rel(10, 10)
    assert (msg["x"], msg["y"]) == (0, 0)
