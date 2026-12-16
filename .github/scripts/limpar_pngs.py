import os
import subprocess
from datetime import datetime
from zoneinfo import ZoneInfo


COMMIT_MESSAGE = "Limpa PNGs antigos do Auxsol"
KEEP_COUNT = 4
INTERVAL_DAYS = 5
TIMEZONE = ZoneInfo("America/Sao_Paulo")


def git(*args):
    return subprocess.check_output(["git", "--literal-pathspecs", *args])


def main():
    last_cleanup = git(
        "log", "-1", "--first-parent", "--format=%ct", f"--grep=^{COMMIT_MESSAGE}$"
    ).strip()
    if last_cleanup and os.environ.get("GITHUB_EVENT_NAME") != "workflow_dispatch":
        today = datetime.now(TIMEZONE).date()
        last_date = datetime.fromtimestamp(int(last_cleanup), TIMEZONE).date()
        if (today - last_date).days < INTERVAL_DAYS:
            print(f"Última limpeza em {last_date:%d/%m/%Y}.")
            return

    paths = git("ls-files", "-z").split(b"\0")
    pngs = [os.fsdecode(path) for path in paths if path.lower().endswith(b".png")]
    history = git("rev-list", "--first-parent", "HEAD").splitlines()
    commit_positions = {commit: index for index, commit in enumerate(history)}
    publications = []
    for path in pngs:
        published_in = git(
            "log", "-1", "--first-parent", "--diff-merges=first-parent", "--no-patch",
            "--diff-filter=A", "--format=%H", "--", path
        ).strip()
        publications.append((commit_positions[published_in], path))

    old_pngs = [path for _, path in sorted(publications)[KEEP_COUNT:]]
    if old_pngs:
        print(git("rm", "--", *old_pngs).decode(errors="replace"), end="")

    git(
        "-c", "user.name=latecnologiaesolucoes",
        "-c", "user.email=55665060+latecnologiaesolucoes@users.noreply.github.com",
        "commit", "--allow-empty", "-m", COMMIT_MESSAGE,
    )
    git("push", "origin", "HEAD:refs/heads/main")
    print(f"{len(old_pngs)} PNG(s) removido(s). {min(len(pngs), KEEP_COUNT)} mantido(s).")


if __name__ == "__main__":
    main()
