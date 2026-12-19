"""Tên quality được prefab Unity hoặc mã game đọc trực tiếp trong dữ liệu addon."""

from units import Unit


_RUNTIME_QUALITY_NAMES = {
    # ChallengeIcon và hai thông báo kết quả thử thách so sánh tên Luck.
    "qualities/root:432/Name": "Luck",
    # Ba tên bên dưới được prefab dùng để tra quality.
    "qualities/root:102029/Name": "Hull",
    "qualities/root:102025/Name": "Terror",
    "qualities/root:111067/Name": "Almost Safe",
}


def retains_runtime_name(unit: Unit) -> bool:
    return _RUNTIME_QUALITY_NAMES.get(unit.key) == unit.src
