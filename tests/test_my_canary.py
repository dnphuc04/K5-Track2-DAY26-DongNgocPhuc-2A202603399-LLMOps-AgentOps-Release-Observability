from lab.canary import StickyRouter


def test_existing_assignments_survive_ramp():
    router = StickyRouter()
    session = next(str(i) for i in range(100) if 5 <= router.bucket(str(i)) < 25)
    router.set_percent(5)
    assert router.assign(session) == "stable"
    router.set_percent(25)
    assert router.assign(session) == "stable"
    router.end_session(session)
    assert router.assign(session) == "canary"
    router.set_percent(50)
    assert router.assign(session) == "canary"


def test_abort_drains_open_sessions_and_routes_new_sessions_to_stable():
    router = StickyRouter()
    router.set_percent(100)
    assert router.assign("z") == router.assign("a") == "canary"
    assert router.abort() == ["a", "z"]
    assert router.canary_percent == 0
    router.set_percent(100)
    assert router.assign("new") == "stable"
    assert router.assign("a") == "canary"
    router.end_session("a")
    assert router.assign("a") == "stable"
    assert router.abort() == ["z"]
