"""单轮双质量垂向模型。相对静平衡位置计算，垂向取向上为正。"""

import math


GRAVITY = 9.81
DEFAULTS = {
    "sprung": 250.0,       # 单角簧载质量 kg
    "unsprung": 35.0,      # 单角非簧载质量 kg
    "tire": 200.0,         # 轮胎垂向刚度 N/mm
    "rate": 30.0,          # 折算到轮心的悬架刚度 N/mm
    "damping": 1500.0,    # 折算到轮心的线性阻尼 N·s/m
    "height": 10.0,        # 平滑凸起峰高 mm；负值表示凹陷
    "duration": 0.1,       # 车轮从进入到离开凸起的时间 s
    "time_step": 0.0002,   # 输出时间间隔 s
    "end_time": 1.0,       # 输出终点 s
}


def _parameters(overrides):
    values = DEFAULTS.copy()
    if overrides is not None:
        unknown = set(overrides).difference(values)
        if unknown:
            raise ValueError("未知参数 " + ", ".join(sorted(unknown)))
        values.update(overrides)
    for name, raw_value in values.items():
        value = float(raw_value)
        if not math.isfinite(value):
            raise ValueError(f"{name} 必须是有限数值")
        if name == "damping" and value < 0:
            raise ValueError("damping 必须大于等于 0")
        if name not in ("height", "damping") and value <= 0:
            raise ValueError(f"{name} 必须大于 0")
        values[name] = value
    return values


def simulate(params=None):
    """返回各时刻的 time (s), road/body/wheel/travel (mm), accel (m/s²), load (N)。

    params 可覆盖 DEFAULTS 中任意参数。body 与 wheel 均为对地的垂向位移增量，
    travel = wheel − body 为悬架相对静态的压缩量，load 为单轮总法向载荷。
    使用单侧弹性轮胎，离地时法向力为零。模型不含俯仰、制动、缓冲块或行程限位。
    """
    p = _parameters(params)
    sprung_mass, wheel_mass = p["sprung"], p["unsprung"]
    wheel_rate = 1000.0 * p["rate"]
    tire_rate = 1000.0 * p["tire"]
    damping = p["damping"]
    height, duration = p["height"] / 1000.0, p["duration"]
    output_step, end_time = p["time_step"], p["end_time"]
    static_load = (sprung_mass + wheel_mass) * GRAVITY

    def road_height(time):
        if 0 < time < duration:
            return height * (1.0 - math.cos(math.tau * time / duration)) / 2.0
        return 0.0

    def tire_load(road, wheel):
        return max(0.0, static_load + tire_rate * (road - wheel))

    def derivative(time, state):
        body, body_speed, wheel, wheel_speed = state
        spring_damper_force = wheel_rate * (wheel - body) + damping * (wheel_speed - body_speed)
        vertical_force_change = tire_load(road_height(time), wheel) - static_load
        return (body_speed, spring_damper_force / sprung_mass,
                wheel_speed, (vertical_force_change - spring_damper_force) / wheel_mass)

    def shifted(state, slope, step):
        return tuple(x + step * v for x, v in zip(state, slope))

    def integrate(time, state, step):
        a = derivative(time, state)
        b = derivative(time + step / 2, shifted(state, a, step / 2))
        c = derivative(time + step / 2, shifted(state, b, step / 2))
        d = derivative(time + step, shifted(state, c, step))
        return tuple(x + step * (v1 + 2 * v2 + 2 * v3 + v4) / 6
                     for x, v1, v2, v3, v4 in zip(state, a, b, c, d))

    # 输出间隔放大时仍在内部细分，分辨短凸起、轮胎振动和快速阻尼响应。
    frequency_bound = math.sqrt(wheel_rate / sprung_mass + (wheel_rate + tire_rate) / wheel_mass)
    damping_rate = damping * (1 / sprung_mass + 1 / wheel_mass)
    max_step = min(duration / 40, 0.1 / max(frequency_bound, damping_rate))

    time = 0.0
    state = (0.0, 0.0, 0.0, 0.0)
    rows = []
    for index in range(math.ceil(end_time / output_step) + 1):
        target = min(index * output_step, end_time)
        if target > time:
            interval = target - time
            substeps = math.ceil(interval / max_step)
            step = interval / substeps
            for substep in range(substeps):
                state = integrate(time + substep * step, state, step)
            time = target
        body, _, wheel, _ = state
        road = road_height(time)
        rows.append({
            "time": time, "road": 1000.0 * road, "body": 1000.0 * body,
            "wheel": 1000.0 * wheel, "travel": 1000.0 * (wheel - body),
            "accel": derivative(time, state)[1], "load": tire_load(road, wheel),
        })
        if time == end_time:
            break
    return rows
