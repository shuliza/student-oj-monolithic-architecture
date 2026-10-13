#!/usr/bin/env python3
"""Reproduce the student SQL editor resize rendering regression.

The script uses the same browser-facing route and resize events as the UI.  It
fails if either splitter leaves a pane with a non-positive/implausibly small
box, causes document overflow, or removes the code/result panels after the
pointer is released.

Run with a local geckodriver listening on port 4444 and the app on 8088.
"""

from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from typing import Any


DRIVER = os.environ.get("WEBDRIVER_URL", "http://127.0.0.1:4444")
APP = os.environ.get("APP_URL", "http://127.0.0.1:8088")


def request(method: str, path: str, payload: Any | None = None) -> dict[str, Any]:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        DRIVER + path,
        data=body,
        headers={"Content-Type": "application/json"},
        method=method,
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        raw = response.read()
    return json.loads(raw) if raw else {}


def api_login() -> dict[str, Any]:
    body = json.dumps(
        {"username": "student01", "password": "123456", "role": "STUDENT"}
    ).encode("utf-8")
    req = urllib.request.Request(
        APP + "/api/auth/login",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as response:
        return json.load(response)


def main() -> int:
    session = request(
        "POST",
        "/session",
        {
            "capabilities": {
                "alwaysMatch": {
                    "browserName": "firefox",
                    "acceptInsecureCerts": True,
                    "moz:firefoxOptions": {"args": ["-headless"]},
                }
            }
        },
    )
    session_id = session["value"]["sessionId"]

    def execute(script: str, args: list[Any] | None = None) -> Any:
        result = request(
            "POST",
            f"/session/{session_id}/execute/sync",
            {"script": script, "args": args or []},
        )
        return result.get("value")

    def navigate(url: str) -> None:
        request("POST", f"/session/{session_id}/url", {"url": url})

    try:
        navigate(APP + "/login")
        time.sleep(0.5)
        user = api_login()
        user_json = json.dumps(
            {key: user[key] for key in (
                "userId", "username", "role", "realName", "studentNo",
                "email", "groupName", "status",
            )},
            ensure_ascii=False,
        )
        execute(
            "localStorage.setItem('token', arguments[0]);"
            "localStorage.setItem('user', arguments[1]);",
            [user["token"], user_json],
        )
        navigate(APP + "/student/editor/3")

        ready = execute(
            """
            return (() => {
              const started = performance.now();
              const ready = () => Boolean(
                document.querySelector('.vertical-workspace-divider') &&
                document.querySelector('.monaco-host') &&
                document.querySelector('.bottom-panel')
              );
              return {ready: ready(), elapsed: performance.now() - started};
            })();
            """
        )
        deadline = time.time() + 10
        while not ready["ready"] and time.time() < deadline:
            time.sleep(0.2)
            ready = execute(
                "return {ready: Boolean(document.querySelector('.vertical-workspace-divider') && document.querySelector('.monaco-host') && document.querySelector('.bottom-panel'))};"
            )
        if not ready["ready"]:
            raise AssertionError("editor did not render its resize panels")

        state = execute(
            """
            return (() => {
              const rect = (selector) => {
                const element = document.querySelector(selector);
                if (!element) return null;
                const box = element.getBoundingClientRect();
                return {x: box.x, y: box.y, width: box.width, height: box.height};
              };
              return {
                bodyWidth: document.body.clientWidth,
                scrollWidth: document.documentElement.scrollWidth,
                problem: rect('.problem-pane'),
                coding: rect('.coding-pane'),
                code: rect('.code-panel'),
                bottom: rect('.bottom-panel'),
                monaco: rect('.monaco-host'),
                monacoEditor: rect('.monaco-editor'),
                grid: getComputedStyle(document.querySelector('.coding-pane')).gridTemplateRows,
              };
            })();
            """
        )

        # Use the actual DOM events used by the component, then release them
        # on document so the test also covers the pointer-leaves-divider path.
        for delta in (-180, 180, -260, 260):
            after = execute(
                """
                const delta = arguments[0];
                const divider = document.querySelector('.vertical-workspace-divider');
                if (!divider) throw new Error('vertical divider missing');
                const box = divider.getBoundingClientRect();
                const x = box.left + box.width / 2;
                const y = box.top + box.height / 2;
                const event = (type, clientY, buttons) => new PointerEvent(type, {
                  bubbles: true, cancelable: true, clientX: x, clientY,
                  pointerId: 41, pointerType: 'mouse', buttons
                });
                divider.dispatchEvent(event('pointerdown', y, 1));
                document.dispatchEvent(event('pointermove', y + delta, 1));
                const rect = (selector) => {
                  const element = document.querySelector(selector);
                  if (!element) return null;
                  const value = element.getBoundingClientRect();
                  return {x: value.x, y: value.y, width: value.width, height: value.height};
                };
                const active = {
                  delta,
                  bodyWidth: document.body.clientWidth,
                  scrollWidth: document.documentElement.scrollWidth,
                  problem: rect('.problem-pane'),
                  coding: rect('.coding-pane'),
                  code: rect('.code-panel'),
                  bottom: rect('.bottom-panel'),
                  monaco: rect('.monaco-host'),
                  monacoEditor: rect('.monaco-editor'),
                  grid: getComputedStyle(document.querySelector('.coding-pane')).gridTemplateRows,
                  dragging: document.body.classList.contains('is-resizing-vertical-split'),
                };
                document.dispatchEvent(event('pointerup', y + delta, 0));
                return {
                  active,
                  released: {
                    bodyWidth: document.body.clientWidth,
                    scrollWidth: document.documentElement.scrollWidth,
                    problem: rect('.problem-pane'),
                    coding: rect('.coding-pane'),
                    code: rect('.code-panel'),
                    bottom: rect('.bottom-panel'),
                    monaco: rect('.monaco-host'),
                    monacoEditor: rect('.monaco-editor'),
                    grid: getComputedStyle(document.querySelector('.coding-pane')).gridTemplateRows,
                    dragging: document.body.classList.contains('is-resizing-vertical-split'),
                  },
                };
                """,
                [delta],
            )
            active = after["active"]
            state = after["released"]
            for selector in ("problem", "coding", "code", "bottom", "monaco"):
                box = active[selector]
                if not box or box["width"] <= 0 or box["height"] <= 0:
                    raise AssertionError(f"{selector} became invisible while dragging delta {delta}: {active}")
            if active["bodyWidth"] != active["scrollWidth"]:
                raise AssertionError(f"drag changed the document width while active: {active}")
            if active["bodyWidth"] < 1000:
                raise AssertionError(f"drag changed the body width while active: {active}")
            for selector in ("problem", "coding", "code", "bottom", "monaco"):
                box = state[selector]
                if not box or box["width"] <= 0 or box["height"] <= 0:
                    raise AssertionError(f"{selector} became invisible after delta {delta}: {after}")
            if after["problem"]["width"] < 250:
                raise AssertionError(f"problem pane collapsed after delta {delta}: {after}")
            if after["coding"]["width"] < 400:
                raise AssertionError(f"coding pane collapsed after delta {delta}: {after}")
            if abs(after["monaco"]["height"] - after["monacoEditor"]["height"]) > 2:
                raise AssertionError(f"Monaco surface is out of sync after delta {delta}: {after}")
            if after["scrollWidth"] > after["bodyWidth"] + 1:
                raise AssertionError(f"resize introduced horizontal overflow after delta {delta}: {after}")
            if after["dragging"]:
                raise AssertionError(f"resize state remained active after delta {delta}: {after}")

        # Exercise the left/right splitter as well.  A stale Monaco width is
        # the other common form of the reported half-white editor: the grid
        # moves, but the canvas continues painting at its old width.
        for target_percent in (24, 60, 35):
            horizontal = execute(
                """
                const targetPercent = arguments[0];
                const divider = document.querySelector('.workspace-divider');
                const workspace = document.querySelector('.workspace');
                if (!divider || !workspace) throw new Error('horizontal divider missing');
                const dividerBox = divider.getBoundingClientRect();
                const workspaceBox = workspace.getBoundingClientRect();
                const y = dividerBox.top + dividerBox.height / 2;
                const event = (type, clientX, buttons) => new PointerEvent(type, {
                  bubbles: true, cancelable: true, clientX, clientY: y,
                  pointerId: 42, pointerType: 'mouse', buttons
                });
                divider.dispatchEvent(event('pointerdown', dividerBox.left + dividerBox.width / 2, 1));
                window.dispatchEvent(event(
                  'pointermove', workspaceBox.left + workspaceBox.width * targetPercent / 100, 1
                ));
                window.dispatchEvent(event(
                  'pointerup', workspaceBox.left + workspaceBox.width * targetPercent / 100, 0
                ));
                const rect = (selector) => {
                  const element = document.querySelector(selector);
                  if (!element) return null;
                  const value = element.getBoundingClientRect();
                  return {x: value.x, y: value.y, width: value.width, height: value.height};
                };
                return {
                  targetPercent,
                  bodyWidth: document.body.clientWidth,
                  scrollWidth: document.documentElement.scrollWidth,
                  problem: rect('.problem-pane'),
                  coding: rect('.coding-pane'),
                  monaco: rect('.monaco-host'),
                  monacoEditor: rect('.monaco-editor'),
                  dragging: document.body.classList.contains('is-resizing-split'),
                };
                """,
                [target_percent],
            )
            if horizontal["problem"]["width"] < 280 or horizontal["coding"]["width"] < 280:
                raise AssertionError(f"horizontal resize collapsed a pane: {horizontal}")
            if abs(horizontal["monaco"]["width"] - horizontal["monacoEditor"]["width"]) > 2:
                raise AssertionError(f"Monaco width is out of sync after horizontal resize: {horizontal}")
            if horizontal["scrollWidth"] > horizontal["bodyWidth"] + 1:
                raise AssertionError(f"horizontal resize introduced overflow: {horizontal}")
            if horizontal["dragging"]:
                raise AssertionError(f"horizontal resize state remained active: {horizontal}")

        # The responsive layout hides the divider on narrow screens.  The
        # hidden grid track must disappear with it; otherwise the result panel
        # is assigned to the old 10px divider row and looks like a white/blank
        # half of the editor.
        request(
            "POST",
            f"/session/{session_id}/window/rect",
            {"width": 800, "height": 900},
        )
        navigate(APP + "/student/editor/3")
        time.sleep(0.8)
        mobile = execute(
            """
            return (() => {
              const rect = (selector) => {
                const element = document.querySelector(selector);
                if (!element) return null;
                const box = element.getBoundingClientRect();
                return {width: box.width, height: box.height};
              };
              return {
                coding: rect('.coding-pane'),
                code: rect('.code-panel'),
                bottom: rect('.bottom-panel'),
                divider: rect('.vertical-workspace-divider'),
                bodyWidth: document.body.clientWidth,
                scrollWidth: document.documentElement.scrollWidth,
              };
            })();
            """
        )
        if not mobile["bottom"] or mobile["bottom"]["height"] < 200:
            raise AssertionError(f"result panel collapsed on narrow layout: {mobile}")
        if not mobile["code"] or mobile["code"]["height"] < 300:
            raise AssertionError(f"code panel collapsed on narrow layout: {mobile}")
        if mobile["scrollWidth"] > mobile["bodyWidth"] + 1:
            raise AssertionError(f"narrow layout introduced horizontal overflow: {mobile}")

        print(json.dumps({"status": "ok", "final": state}, ensure_ascii=False))
        return 0
    finally:
        try:
            request("DELETE", f"/session/{session_id}")
        except (urllib.error.URLError, urllib.error.HTTPError):
            pass


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (AssertionError, urllib.error.URLError, urllib.error.HTTPError) as error:
        print(json.dumps({"status": "failed", "error": str(error)}, ensure_ascii=False))
        raise SystemExit(1)
