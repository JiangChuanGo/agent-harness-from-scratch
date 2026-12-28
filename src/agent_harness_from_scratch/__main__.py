import argparse
from pathlib import Path

from .config import apply_config
from .replay import export
from .web import NOTES, experiment, serve


def main():
    parser = argparse.ArgumentParser(description="运行教学 Harness。默认离线，回放包含明文消息。")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--notes", action="store_true", help="离线演示记忆与工作区笔记读取")
    modes.add_argument("--live", metavar="TASK", help="向配置的模型发送任务")
    modes.add_argument("--scenario", choices=("skills", "mcp"),
                       help="离线演示：skills 按需读取技能，mcp 调用本地外部工具")
    parser.add_argument("--budget", type=int, help="每次请求最多包含的消息数")
    parser.add_argument("--stream", action="store_true", help="启用离线模拟流式分片")
    parser.add_argument("--compact", action="store_true", help="启用结构化事实压缩")
    parser.add_argument("--compact-limit", type=int, default=8192,
                        help="压缩模式输入上限，单位 bytes（默认 8192）")
    parser.add_argument("--compact-reserve", type=int, default=1024,
                        help="压缩模式输出预留量（默认 1024）")
    parser.add_argument("--checkpoint", type=Path, help="检查点文件路径")
    parser.add_argument("--resume", type=Path, help="从检查点恢复任务")
    parser.add_argument("--stop-after", type=int, help="完成指定轮次后暂停并保存检查点")
    parser.add_argument("--html", type=Path, help="导出本地回放")
    parser.add_argument("--port", type=int, default=8765, help="本地工作台端口")
    parser.add_argument("--cli", action="store_true", help="单次运行算术实验")
    args = parser.parse_args()
    if args.stop_after is not None:
        if not 1 <= args.stop_after <= 100:
            parser.error("--stop-after 必须在 1 到 100 之间")
        if args.checkpoint is None:
            parser.error("--stop-after 需要同时指定 --checkpoint")
    if not (0 < args.compact_limit <= 1000000):
        parser.error("--compact-limit 必须在 1 到 1000000 之间")
    if not (0 <= args.compact_reserve < args.compact_limit):
        parser.error("--compact-reserve 必须小于 --compact-limit")
    cli_requested = any((
        args.cli, args.notes, args.live is not None, args.scenario is not None,
        args.html is not None, args.budget is not None, args.stream, args.compact,
        args.checkpoint is not None, args.resume is not None,
        args.stop_after is not None,
    ))
    if not cli_requested:
        return serve(args.port)
    events = []
    try:
        if args.live is not None:
            apply_config()
        if args.scenario is not None:
            mode = args.scenario
        elif args.notes:
            mode = "notes"
        elif args.live is not None:
            mode = "live"
        else:
            mode = "math"
        options = {}
        if args.stream:
            options["stream"] = True
        if args.compact:
            options.update(compact=True, compact_limit=args.compact_limit,
                           compact_reserve=args.compact_reserve)
        if args.checkpoint is not None:
            options["checkpoint"] = args.checkpoint
        if args.resume is not None:
            options["resume"] = args.resume
        if args.stop_after is not None:
            options["stop_after"] = args.stop_after
        answer, _ = experiment(
            mode, args.live, NOTES,
            budget=7 if args.budget is None else args.budget,
            emit=events.append if args.html else None, **options,
        )
        if answer is None:
            path = args.checkpoint or args.resume
            print(f"已暂停，检查点：{path}")
        else:
            print(answer)
    except (RuntimeError, ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")
    finally:
        if events and args.html:
            export(events, args.html, live=args.live is not None)


if __name__ == "__main__":
    main()
