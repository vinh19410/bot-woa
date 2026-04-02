# bot/game/actions.py — Game-specific action dispatcher
# Maps detected template names to tap actions
import time
from dataclasses import dataclass, field
from typing import Optional
import numpy as np
from loguru import logger

from bot.core.adb_controller import AdbController
from bot.core.screen_capture import ScreenCapture
from bot.core.template_matcher import TemplateMatcher, MatchResult
from bot.config import TAP_DELAY, SCREEN_WIDTH, SCREEN_HEIGHT, RESET_TAP_POINTS


@dataclass
class SequenceStep:
    """Một bước trong chuỗi hành động: tìm template và tap N lần."""
    template: str
    times: int = 1
    # tap_center_on_not_found → nếu template không tìm thấy, tap giữa màn hình để reset UI
    tap_center_on_not_found: bool = False
    # fixed_x/fixed_y → nếu set, tap vào toạ độ cố định thay vì dùng MatchResult coords
    fixed_x: Optional[int] = None
    fixed_y: Optional[int] = None
    # fallback_x/fallback_y → nếu template KHÔNG tìm thấy VÀ có fallback coords,
    #                          tap ở đây thay vì bỏ qua sequence (OR fallback behavior)
    fallback_x: Optional[int] = None
    fallback_y: Optional[int] = None


@dataclass
class GameAction:
    """Defines what to do when a template is matched."""
    description: str
    # tap_at_match=True → tap at MatchResult coords; False → use fixed_x/fixed_y
    tap_at_match: bool = True
    fixed_x: Optional[int] = None
    fixed_y: Optional[int] = None
    # redirect_to → khi detect template này, tìm và tap vào template khác thay thế
    redirect_to: Optional[str] = None
    # then_tap → sau khi tap redirect_to (hoặc tap chính nó), tìm và tap thêm template này
    then_tap: Optional[str] = None
    # then_tap_fallback → thử template này nếu then_tap không tìm thấy trên màn hình
    then_tap_fallback: Optional[str] = None
    # then_tap_center → sau khi tap xong, tap vào giữa màn hình để reset UI
    then_tap_center: bool = False
    # requires → template phải hiện diện trên màn hình thì action mới hợp lệ;
    #             nếu không thấy → tap center + skip
    requires: Optional[str] = None
    # sequence → chuỗi hành động tuần tự (nếu set, bỏ qua tap_at_match/redirect_to/then_tap)
    sequence: list[SequenceStep] = field(default_factory=list)
    # sequence_only → nếu True, action chỉ được gọi từ trong sequence, không dispatch trực tiếp
    sequence_only: bool = False
    # priority → ưu tiên dispatch khi nhiều template cùng vượt threshold;
    #            số lớn hơn = ưu tiên cao hơn (tiebreaker: confidence score)
    priority: int = 0
    # post_delay → sleep N giây sau khi hoàn tất action (dùng khi cần chờ game phục hồi)
    post_delay: float = 0.0


# Registry: template_name → GameAction
# Add new entries here as new game signals are identified
ACTION_REGISTRY: dict[str, GameAction] = {
    "btn-need-action": GameAction(
        description="Tap nút cần hành động — chỉ khi không có panel nào đang hiện",
        tap_at_match=True,
        priority=-1,  # luôn thua mọi panel button (priority=0) khi cùng frame
    ),
    "btn-allow-landing": GameAction(
        description="Cho phép máy bay hạ cánh",
        tap_at_match=True,
    ),
    "btn-choose-slot": GameAction(
        description="Chọn vị trí đỗ → tap để mở panel → tap slot trống → xác nhận → reset UI",
        tap_at_match=True,   # tap yellow button trước để mở panel
        then_tap_center=True,  # tap center sau sequence để dismiss panel/reset UI
        sequence=[
            # Tìm slot trống; nếu không thấy template → fallback tap vị trí slot đầu tiên
            SequenceStep("btn-empty-slot", fallback_x=470, fallback_y=627),
            SequenceStep("btn-confirm"),
        ],
    ),
    "btn-push-back": GameAction(
        description="Đẩy máy bay ra",
        tap_at_match=True,
    ),
    "btn-taxi": GameAction(
        description="Đưa máy bay vào vị trí đỗ",
        tap_at_match=True,
    ),
    "btn-confirm-collect-reward": GameAction(
        description="Xác nhận thu thập reward → thu thập",
        tap_at_match=True,
        then_tap="btn-collect-reward",
        then_tap_fallback="btn-claim",
    ),
    "btn-collect-reward": GameAction(
        description="Thu thập reward sau nhiệm vụ",
        tap_at_match=True,
    ),
    "btn-confirm": GameAction(
        description="Xác nhận popup → tap giữa màn hình",
        tap_at_match=True,
        then_tap_center=True,
    ),
    "btn-empty-slot": GameAction(
        description="Chọn slot trống",
        tap_at_match=True,
    ),
    "btn-take-off": GameAction(
        description="Cất cánh",
        tap_at_match=True,
    ),
    "btn-prepare": GameAction(
        description="Chuẩn bị → tap để mở panel → add ×15 → auto → start process",
        tap_at_match=True,
        sequence=[
            SequenceStep("btn-add", times=15, tap_center_on_not_found=True, fixed_x=785, fixed_y=405),
            SequenceStep("btn-auto"),
            SequenceStep("btn-start-process"),
        ],
    ),
    "btn-add": GameAction(
        description="Thêm (chỉ từ sequence btn-prepare)",
        tap_at_match=True,
        sequence_only=True,
    ),
    "btn-auto": GameAction(
        description="Chế độ tự động (chỉ từ sequence btn-prepare)",
        tap_at_match=True,
        sequence_only=True,
    ),
    "btn-start-process": GameAction(
        description="Bắt đầu quy trình",
        tap_at_match=True,
    ),
    "btn-waiting": GameAction(
        description="Đang chờ",
        tap_at_match=True,
    ),
    "btn-claim": GameAction(
        description="Nhận thưởng",
        tap_at_match=True,
    ),
    "btn-queue-go": GameAction(
        description="Đi đến hàng đợi và xuất phát",
        tap_at_match=True,
    ),
    "btn-snow": GameAction(
        description="Snow",
        tap_at_match=True,
    ),
    "btn-runway-occupied": GameAction(
        description="Đường băng bị chiếm → tap center để dismiss panel",
        tap_at_match=False,
        fixed_x=SCREEN_WIDTH // 2,
        fixed_y=SCREEN_HEIGHT // 2,
    ),
    "btn-renew": GameAction(
        description="Làm mới hợp đồng",
        tap_at_match=True,
    ),
    "btn-extends": GameAction(
        description="Gia hạn hợp đồng",
        tap_at_match=True,
    ),
    "panel-khong-du": GameAction(
        description="Đội xử lý không đủ → tap panel rồi tap center reset UI, chờ 30s",
        tap_at_match=True,  # tap vào panel để dismiss, sau đó then_tap_center reset UI
        then_tap_center=True,
        post_delay=30.0,
        priority=1,  # ưu tiên cao để xử lý trước các button thông thường
    ),
}


class ActionDispatcher:
    def __init__(self, adb: AdbController, matcher: TemplateMatcher):
        self._adb = adb
        self._matcher = matcher

    def dispatch(self, match: MatchResult, screen: np.ndarray) -> bool:
        """Execute action for matched template. Returns True if action taken."""
        action = ACTION_REGISTRY.get(match.template_name)
        if action is None:
            logger.warning(f"No action registered for template: {match.template_name}")
            return False

        # sequence_only → block dispatch trực tiếp, chỉ cho phép gọi từ trong sequence
        if action.sequence_only:
            logger.debug(f"'{match.template_name}' is sequence_only — skipped direct dispatch")
            return True

        # requires → kiểm tra precondition trước khi chạy action
        if action.requires:
            if self._matcher.find_one(screen, action.requires) is None:
                logger.info(f"Precondition '{action.requires}' not met for '{match.template_name}' — tap center, skip")
                self._tap_center_if(True)
                return True  # skip cleanly, không retry

        # sequence → nếu tap_at_match=True, tap trigger trước để mở panel/dialog,
        #            re-capture frame mới rồi mới chạy sequence; sau đó tap center nếu cần
        if action.sequence:
            if action.tap_at_match:
                logger.info(f"Action: {action.description} → tap trigger ({match.x}, {match.y})")
                self._adb.tap(match.x, match.y)
                time.sleep(TAP_DELAY)
                fresh = self._fresh_screen()
                if fresh is not None:
                    screen = fresh
            result = self._execute_sequence(action.description, action.sequence, screen)
            self._tap_center_if(action.then_tap_center)
            self._post_delay_if(action.post_delay)
            return result

        # redirect_to → tìm template khác trên màn hình hiện tại và tap vào đó
        if action.redirect_to:
            redirect_match = self._matcher.find_one(screen, action.redirect_to)
            if redirect_match is None:
                logger.warning(f"Redirect target '{action.redirect_to}' not found on screen")
                return True  # skip, không retry trigger
            x, y = redirect_match.x, redirect_match.y
            logger.info(f"Action: {action.description} → redirect tap({x}, {y})")
            self._adb.tap(x, y)
            time.sleep(TAP_DELAY)
            # Re-capture để then_tap dùng frame mới sau khi redirect đã tap
            fresh = self._fresh_screen()
            if fresh is not None:
                self._tap_then(action.then_tap, fresh, action.then_tap_fallback)
            self._tap_center_if(action.then_tap_center)
            self._post_delay_if(action.post_delay)
            return True

        if action.tap_at_match:
            x, y = match.x, match.y
        elif action.fixed_x is not None and action.fixed_y is not None:
            x, y = action.fixed_x, action.fixed_y
        else:
            logger.error(f"Action '{match.template_name}' has no valid tap coords")
            return False

        logger.info(f"Action: {action.description} → tap({x}, {y})")
        self._adb.tap(x, y)
        time.sleep(TAP_DELAY)
        # Re-capture để then_tap dùng frame mới sau khi tap chính
        fresh = self._fresh_screen()
        if fresh is not None:
            self._tap_then(action.then_tap, fresh, action.then_tap_fallback)
        self._tap_center_if(action.then_tap_center)
        self._post_delay_if(action.post_delay)
        return True

    def _execute_sequence(self, description: str, steps: list[SequenceStep], screen: np.ndarray) -> bool:
        """Thực thi chuỗi hành động tuần tự.
        Re-capture màn hình sau mỗi step để đảm bảo coords luôn fresh.
        Dừng nếu không tìm thấy bất kỳ bước nào.
        """
        logger.info(f"Sequence start: {description}")
        current_screen = screen
        for step in steps:
            result = self._matcher.find_one(current_screen, step.template)
            if result is None:
                # fallback_x/fallback_y → tap ở toạ độ dự phòng thay vì bỏ qua sequence
                if step.fallback_x is not None and step.fallback_y is not None:
                    logger.info(f"Sequence: '{step.template}' not found — fallback tap ({step.fallback_x},{step.fallback_y})")
                    for _ in range(step.times):
                        self._adb.tap(step.fallback_x, step.fallback_y)
                        time.sleep(TAP_DELAY)
                    raw = self._adb.screencap()
                    if raw is None:
                        logger.warning("Sequence: screencap failed after fallback — aborting")
                        return False
                    current_screen = ScreenCapture.to_array(raw)
                    continue
                logger.warning(f"Sequence: '{step.template}' not found — skipping sequence, moving on")
                if step.tap_center_on_not_found:
                    self._tap_center_if(True)
                return True  # coi như đã xử lý để bot không lặp lại trigger cùng frame
            # Dùng fixed coords nếu được set, ngược lại dùng MatchResult coords
            tap_x = step.fixed_x if step.fixed_x is not None else result.x
            tap_y = step.fixed_y if step.fixed_y is not None else result.y
            for _ in range(step.times):
                self._adb.tap(tap_x, tap_y)
                time.sleep(TAP_DELAY)
            logger.info(f"Sequence: '{step.template}' tapped {step.times}× @ ({tap_x},{tap_y})")
            # Re-capture màn hình sau mỗi step để step tiếp theo dùng frame mới nhất
            raw = self._adb.screencap()
            if raw is None:
                logger.warning("Sequence: screencap failed after step — aborting")
                return False
            current_screen = ScreenCapture.to_array(raw)
        logger.info(f"Sequence done: {description}")
        return True

    def _tap_center_if(self, enabled: bool) -> None:
        """Tap tuần tự qua RESET_TAP_POINTS để reset UI (nếu enabled).
        Thử nhiều điểm khác nhau phòng trường hợp tap center không đủ để dismiss dialog.
        """
        if not enabled:
            return
        for x, y in RESET_TAP_POINTS:
            logger.info(f"Reset UI tap: ({x}, {y})")
            self._adb.tap(x, y)
            time.sleep(TAP_DELAY)

    def _post_delay_if(self, delay: float) -> None:
        """Sleep thêm N giây sau action nếu delay > 0 (dùng khi game cần thời gian phục hồi)."""
        if delay > 0:
            logger.info(f"Post-action delay: {delay:.0f}s — waiting for game to recover...")
            time.sleep(delay)

    def _fresh_screen(self) -> Optional[np.ndarray]:
        """Chụp màn hình mới nhất từ thiết bị. Trả None nếu thất bại."""
        raw = self._adb.screencap()
        if raw is None:
            logger.warning("screencap failed — cannot get fresh screen")
            return None
        return ScreenCapture.to_array(raw)

    def _tap_then(self, template_name: Optional[str], screen: np.ndarray,
                  fallback: Optional[str] = None) -> None:
        """Tìm và tap template bổ sung sau action chính (best-effort, không fail nếu không thấy).
        Nếu template_name không tìm thấy và fallback được set, thử tap fallback thay thế."""
        if not template_name:
            return
        result = self._matcher.find_one(screen, template_name)
        if result is None:
            if fallback:
                logger.warning(f"then_tap '{template_name}' not found — trying fallback '{fallback}'")
                result = self._matcher.find_one(screen, fallback)
                if result is None:
                    logger.warning(f"then_tap fallback '{fallback}' also not found on screen")
                    return
                template_name = fallback
            else:
                logger.warning(f"then_tap target '{template_name}' not found on screen")
                return
        logger.info(f"then_tap: '{template_name}' → tap({result.x}, {result.y})")
        self._adb.tap(result.x, result.y)
        time.sleep(TAP_DELAY)
