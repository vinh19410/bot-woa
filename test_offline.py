#!/usr/bin/env python3
"""
Offline test suite for World of Airport Bot
Tests syntax, imports, and core module functionality without ADB devices.
"""
import sys
import io
from pathlib import Path

# Add bot package to path
sys.path.insert(0, str(Path(__file__).parent))

def test_syntax_check():
    """Test 1: Syntax check all .py files with py_compile"""
    print("\n" + "=" * 60)
    print("TEST 1: SYNTAX CHECK")
    print("=" * 60)

    import py_compile
    import glob

    py_files = glob.glob("bot/**/*.py", recursive=True)
    errors = []

    for py_file in sorted(py_files):
        try:
            py_compile.compile(py_file, doraise=True)
            print(f"✓ {py_file}")
        except py_compile.PyCompileError as e:
            print(f"✗ {py_file}: {e}")
            errors.append((py_file, e))

    assert not errors, f"Syntax errors found in {len(errors)} files"
    print(f"\n✓ Syntax check passed ({len(py_files)} files)")
    return True


def test_import_check():
    """Test 2: Import check — verify all modules can be imported"""
    print("\n" + "=" * 60)
    print("TEST 2: IMPORT CHECK")
    print("=" * 60)

    try:
        print("Importing bot.config...")
        import bot.config
        print("✓ bot.config")

        print("Importing bot.core.screen_capture...")
        from bot.core.screen_capture import ScreenCapture
        print("✓ bot.core.screen_capture.ScreenCapture")

        print("Importing bot.core.template_matcher...")
        from bot.core.template_matcher import MatchResult, TemplateMatcher
        print("✓ bot.core.template_matcher.MatchResult")
        print("✓ bot.core.template_matcher.TemplateMatcher")

        print("Importing bot.core.state_machine...")
        from bot.core.state_machine import StateMachine, BotState
        print("✓ bot.core.state_machine.StateMachine")
        print("✓ bot.core.state_machine.BotState")

        print("Importing bot.game.actions...")
        from bot.game.actions import ActionDispatcher, ACTION_REGISTRY
        print("✓ bot.game.actions.ActionDispatcher")
        print("✓ bot.game.actions.ACTION_REGISTRY")

        print("\n✓ All imports successful")
        return True

    except Exception as e:
        print(f"\n✗ Import failed: {e}")
        import traceback
        traceback.print_exc()
        raise


def test_screen_capture():
    """Test 3: Unit test ScreenCapture with in-memory PNG"""
    print("\n" + "=" * 60)
    print("TEST 3: SCREENCAPTURE UNIT TEST")
    print("=" * 60)

    from PIL import Image
    import numpy as np
    from bot.core.screen_capture import ScreenCapture

    # Create a small test image (20x15 RGB)
    test_img = Image.new("RGB", (20, 15), color=(100, 150, 200))
    png_bytes = io.BytesIO()
    test_img.save(png_bytes, format="PNG")
    png_bytes = png_bytes.getvalue()

    print(f"Created test PNG: {len(png_bytes)} bytes")

    # Test to_array()
    print("Testing ScreenCapture.to_array()...")
    arr = ScreenCapture.to_array(png_bytes)
    assert arr.shape == (15, 20, 3), f"Expected shape (15, 20, 3), got {arr.shape}"
    assert arr.dtype == np.uint8, f"Expected dtype uint8, got {arr.dtype}"
    print(f"✓ to_array() returned shape {arr.shape}, dtype {arr.dtype}")

    # Test to_gray()
    print("Testing ScreenCapture.to_gray()...")
    gray = ScreenCapture.to_gray(png_bytes)
    assert gray.shape == (15, 20), f"Expected shape (15, 20), got {gray.shape}"
    assert gray.dtype == np.uint8, f"Expected dtype uint8, got {gray.dtype}"
    print(f"✓ to_gray() returned shape {gray.shape}, dtype {gray.dtype}")

    print("\n✓ ScreenCapture tests passed")
    return True


def test_state_machine():
    """Test 4: Unit test StateMachine transitions"""
    print("\n" + "=" * 60)
    print("TEST 4: STATE MACHINE UNIT TEST")
    print("=" * 60)

    from bot.core.state_machine import StateMachine, BotState

    sm = StateMachine()

    # Initial state should be IDLE
    assert sm.state == BotState.IDLE, f"Expected IDLE, got {sm.state}"
    print(f"✓ Initial state: {sm.state.name}")

    # Test on_match_found() → ACTING
    print("Testing on_match_found()...")
    sm.on_match_found()
    assert sm.state == BotState.ACTING, f"Expected ACTING after match, got {sm.state}"
    print(f"✓ After match_found: {sm.state.name}")

    # Test on_action_done() → SCANNING
    print("Testing on_action_done()...")
    sm.on_action_done()
    assert sm.state == BotState.SCANNING, f"Expected SCANNING after action done, got {sm.state}"
    print(f"✓ After action_done: {sm.state.name}")

    # Test on_no_match() (3x → WAITING)
    print("Testing on_no_match() transitions...")
    sm.on_no_match()
    assert sm.state == BotState.SCANNING, "Should stay in SCANNING after 1st no_match"
    print(f"✓ After 1st no_match: {sm.state.name}")

    sm.on_no_match()
    assert sm.state == BotState.SCANNING, "Should stay in SCANNING after 2nd no_match"
    print(f"✓ After 2nd no_match: {sm.state.name}")

    sm.on_no_match()
    assert sm.state == BotState.WAITING, f"Expected WAITING after 3 no_matches, got {sm.state}"
    print(f"✓ After 3rd no_match: {sm.state.name}")

    # Test on_error() → ERROR
    print("Testing on_error()...")
    sm.on_error()
    assert sm.state == BotState.ERROR, f"Expected ERROR, got {sm.state}"
    print(f"✓ After error: {sm.state.name}")

    # Test on_recover() → SCANNING
    print("Testing on_recover()...")
    sm.on_recover()
    assert sm.state == BotState.SCANNING, f"Expected SCANNING after recover, got {sm.state}"
    print(f"✓ After recover: {sm.state.name}")

    print("\n✓ StateMachine tests passed")
    return True


def test_action_registry():
    """Test 5: Unit test ACTION_REGISTRY"""
    print("\n" + "=" * 60)
    print("TEST 5: ACTION_REGISTRY UNIT TEST")
    print("=" * 60)

    from bot.game.actions import ACTION_REGISTRY, GameAction

    # Check all 4 expected keys present
    expected_keys = {"btn-tap-plane", "btn-collect-reward", "btn-confirm", "btn-skip"}
    actual_keys = set(ACTION_REGISTRY.keys())

    print(f"Expected keys: {expected_keys}")
    print(f"Actual keys:   {actual_keys}")

    assert actual_keys == expected_keys, f"Keys mismatch. Missing: {expected_keys - actual_keys}, Extra: {actual_keys - expected_keys}"
    print("✓ All 4 expected keys present")

    # Check all actions have tap_at_match=True
    print("\nChecking tap_at_match=True for all actions...")
    for key, action in ACTION_REGISTRY.items():
        assert isinstance(action, GameAction), f"{key}: expected GameAction instance"
        assert action.tap_at_match is True, f"{key}: expected tap_at_match=True, got {action.tap_at_match}"
        assert action.description, f"{key}: missing description"
        print(f"✓ {key}: tap_at_match={action.tap_at_match}, desc='{action.description}'")

    print("\n✓ ACTION_REGISTRY tests passed")
    return True


def test_template_matcher_empty():
    """Test 6: Unit test TemplateMatcher with empty templates dir"""
    print("\n" + "=" * 60)
    print("TEST 6: TEMPLATE_MATCHER UNIT TEST (empty dir)")
    print("=" * 60)

    from bot.core.template_matcher import TemplateMatcher
    from bot.config import TEMPLATES_DIR

    print(f"Templates dir: {TEMPLATES_DIR}")

    # Create TemplateMatcher (it will load templates from TEMPLATES_DIR)
    # Since we have real templates, we test it loads without crashing
    try:
        matcher = TemplateMatcher()
        print(f"✓ TemplateMatcher initialized successfully")
        print(f"✓ Loaded {len(matcher._templates)} templates")
        print(f"✓ No crash during loading")
        return True
    except Exception as e:
        print(f"✗ TemplateMatcher initialization failed: {e}")
        raise


def test_match_result_dataclass():
    """Test 7: Unit test MatchResult dataclass"""
    print("\n" + "=" * 60)
    print("TEST 7: MATCHRESULT DATACLASS UNIT TEST")
    print("=" * 60)

    from bot.core.template_matcher import MatchResult

    # Create instance
    result = MatchResult(
        template_name="btn-test",
        x=100,
        y=200,
        confidence=0.95
    )

    # Check fields
    assert result.template_name == "btn-test", f"Expected template_name='btn-test', got '{result.template_name}'"
    assert result.x == 100, f"Expected x=100, got {result.x}"
    assert result.y == 200, f"Expected y=200, got {result.y}"
    assert result.confidence == 0.95, f"Expected confidence=0.95, got {result.confidence}"

    print(f"✓ MatchResult fields correct:")
    print(f"  - template_name: {result.template_name}")
    print(f"  - x: {result.x}")
    print(f"  - y: {result.y}")
    print(f"  - confidence: {result.confidence}")

    print("\n✓ MatchResult dataclass tests passed")
    return True


def main():
    """Run all tests"""
    print("\n")
    print("╔" + "═" * 58 + "╗")
    print("║" + " WORLD OF AIRPORT BOT - OFFLINE TEST SUITE ".center(58) + "║")
    print("╚" + "═" * 58 + "╝")

    tests = [
        ("Syntax Check", test_syntax_check),
        ("Import Check", test_import_check),
        ("ScreenCapture Unit Test", test_screen_capture),
        ("StateMachine Unit Test", test_state_machine),
        ("ACTION_REGISTRY Unit Test", test_action_registry),
        ("TemplateMatcher Unit Test", test_template_matcher_empty),
        ("MatchResult Dataclass Test", test_match_result_dataclass),
    ]

    results = []
    for name, test_func in tests:
        try:
            passed = test_func()
            results.append((name, "PASS", None))
        except AssertionError as e:
            results.append((name, "FAIL", str(e)))
        except Exception as e:
            results.append((name, "ERROR", str(e)))

    # Print summary
    print("\n\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    for name, status, error in results:
        symbol = "✓" if status == "PASS" else "✗"
        print(f"{symbol} {name}: {status}")
        if error:
            print(f"  Error: {error}")

    passed = sum(1 for _, status, _ in results if status == "PASS")
    failed = sum(1 for _, status, _ in results if status != "PASS")

    print(f"\nTotal: {passed} passed, {failed} failed")

    if failed > 0:
        print("\n✗ TESTS FAILED")
        sys.exit(1)
    else:
        print("\n✓ ALL TESTS PASSED")
        sys.exit(0)


if __name__ == "__main__":
    main()
