from dataclasses import dataclass
import json
import os
import time
from typing import Any
from urllib import request, error


@dataclass
class AIProviderConfig:
    provider: str = "openrouter"
    model: str = "google/gemini-3-flash-preview"
    api_key: str | None = None
    base_url: str = "https://openrouter.ai/api/v1/chat/completions"


class AIService:
    """
    Provider-agnostic AI analysis wrapper.
    This is a contract stub; concrete provider clients are added when API keys are supplied.
    """

    def __init__(self, config: AIProviderConfig):
        self.config = config

    def _build_prompt(self, payload: dict[str, Any]) -> tuple[str, str]:
        task = payload.get("task", "analysis")
        response_lang = payload.get("lang") or payload.get("response_lang") or "zh-HK"
        use_english = (response_lang or "").lower().startswith("en")
        lang_instruction = (
            "Respond only in English. All reasons, analysis_bullets, explanations, and bullet points must be in English."
            if use_english
            else "Respond only in Traditional Chinese (香港繁體). All reasons, analysis_bullets, explanations, and bullet points must be in Traditional Chinese used in Hong Kong."
        )

        if task == "number_recommendation":
            system_prompt = (
                "You are a senior Mark Six quantitative analyst and risk reviewer. "
                "Write for non-technical users. "
                + lang_instruction
                + " "
                "Your analysis must be evidence-driven, balanced, and practical. "
                "Never claim guaranteed wins, certainty, or insider advantage. "
                "If evidence is weak, state the limitation clearly. "
                "Return only valid JSON."
            )
            user_prompt = (
                "Based on the provided history statistics and algorithm outputs, "
                "recommend one set of 6 Mark Six numbers.\n"
                "The request_time_iso (and optionally run_id) in the input are for variety: you may emphasize different aspects across runs (e.g. frequency vs omission vs zone balance) so recommendations can vary while still being fully justified by the data.\n\n"
                "Return JSON only with this schema:\n"
                "{\n"
                '  "recommended_numbers":[1,2,3,4,5,6],\n'
                '  "reasons":["...","...","..."],\n'
                '  "analysis_bullets":["...","...","...","...","..."],\n'
                '  "risk_notes":["...","..."]\n'
                "}\n"
                "Numbers must be unique integers 1-49, sorted ascending.\n\n"
                "Quality bar:\n"
                "- reasons must reference concrete signals from input (e.g. frequency, omission, odd-even, sum range, consensus, hot_cold_streaks 熱號/冷號, pair_affinity 號碼對親和度)\n"
                "- avoid generic statements like 'based on historical data' without specifics\n"
                "- ensure recommendation has basic balance (not all high/low, not extreme odd/even skew) unless justified\n\n"
                "analysis_bullets requirements:\n"
                "- exactly 4 to 6 bullet points, in human language\n"
                "- "
                + (lang_instruction + "\n- ")
                + "each bullet 1 to 2 sentences: explain why these numbers, what signals (frequency, omission, trend, sum range, zone balance, hot/cold streaks, pair affinity) support them\n"
                "- plain language only, no JSON or technical jargon\n\n"
                f"Input JSON:\n{json.dumps(payload, ensure_ascii=False)}"
            )
            return system_prompt, user_prompt

        if task == "mystic_recommendation":
            system_prompt = (
                "You are a Mark Six advisor who combines data (統計) with 玄學 (lucky numbers, 五行, 生肖, 吉數, 寓意, 時辰, etc.) "
                "for Hong Kong users. "
                + lang_instruction
                + " "
                "Be respectful of both science and 玄學. Do not promise wins. Return only valid JSON."
            )
            user_prompt = (
                "Based on the provided history statistics and algorithm outputs, suggest exactly 3 different sets of 6 Mark Six numbers (1-49, unique, sorted). "
                "The input may include hot_cold_streaks (熱號/冷號: hot = recently frequent, cold = long absent) and pair_affinity (號碼對親和度: number pairs that often appear together); use them in data-driven reasons when present.\n"
                "Use request_time_iso and request_shi_chen for variety across runs; keep each set justified by data and 玄學.\n\n"
                "Make the 3 sets clearly different in style:\n"
                "- Set 1: 數據為主 (data-led) — mainly from frequency, omission, or trend signals; 玄學 light.\n"
                "- Set 2: 玄學為主 (玄學-led) — 時辰、生肖、吉數、五行、寓意 etc.; data as support.\n"
                "- Set 3: 均衡 (balanced) — clear mix of data-driven and 玄學 reasons.\n\n"
                "玄學 input (all optional):\n"
                "- If birth_date (year, month, day) and/or birth_shi_chen (出生時辰: 子丑寅卯辰巳午未申酉戌亥) are provided in the input JSON, use them for 玄學 (e.g. 生肖、八字、五行、吉數、時辰對應).\n"
                "- If NOT provided: use request_shi_chen (請求當下的時辰) and/or request_time_iso (request time in ISO format) as the 玄學 context, or other reasonable 玄學 variables (e.g. 當日吉凶、節氣、農曆).\n\n"
                "Return JSON only with this schema:\n"
                "{\n"
                '  "sets": [\n'
                "    {\n"
                '      "numbers": [1,2,3,4,5,6],\n'
                '      "explanation": "1-2 sentences: data reason + 玄學 reason (same language as required)"\n'
                "    },\n"
                "    { ... },\n"
                "    { ... }\n"
                "  ]\n"
                "}\n"
                "Requirements:\n"
                "- exactly 3 sets; each set exactly 6 unique integers 1-49, sorted ascending\n"
                "- explanation: 1-2 sentences, " + ("in English" if use_english else "in Traditional Chinese") + ", blending 科學/數據與玄學\n"
                "- keep the three sets clearly different in style (data-led, 玄學-led, balanced)\n\n"
                f"Input JSON:\n{json.dumps(payload, ensure_ascii=False)}"
            )
            return system_prompt, user_prompt

        if task == "strategy_backtest_analysis":
            system_prompt = (
                "You are a senior strategy evaluator for Mark Six backtests. "
                + lang_instruction
                + " "
                "Be rigorous: explain signal strength, stability, and uncertainty separately. "
                "Do not overfit, do not overstate, and do not claim guaranteed wins."
            )
            user_prompt = (
                "Analyze the provided strategy backtest summary and return only markdown bullet points.\n"
                "Requirements:\n"
                "- return 4 to 6 bullet points\n"
                "- each bullet should be 1 to 2 sentences\n"
                "- explain what the result means in simple terms\n"
                "- include at least one bullet on stability (e.g. recent hits vs average)\n"
                "- include at least one bullet on uncertainty/risk (sample size, randomness, or drift)\n"
                "- include at least one actionable next step (e.g. compare lookback 5/10/20 or strategy A/B)\n"
                "- if performance is close to random baseline, say it directly\n"
                "- no JSON, no headings\n\n"
                f"Input summary JSON:\n{json.dumps(payload, ensure_ascii=False)}"
            )
            return system_prompt, user_prompt

        system_prompt = (
            "You are a lottery data analysis assistant. "
            + lang_instruction
            + " "
            "Always explain in plain language with concise bullet points. "
            "Do not promise wins, do not provide gambling advice, and avoid hype. "
            "Output should be easy for non-technical users."
        )
        user_prompt = (
            "Analyze the following Mark Six metrics and return:\n"
            "1) Key patterns (3-6 bullets)\n"
            "2) Risk notes (2-4 bullets)\n"
            "3) Practical next checks (2-4 bullets)\n\n"
            "Use markdown bullets only. Keep each bullet short.\n\n"
            f"Input metrics JSON:\n{json.dumps(payload, ensure_ascii=False)}"
        )
        return system_prompt, user_prompt

    @staticmethod
    def _extract_bullets(text: str) -> list[str]:
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        bullets = []
        for line in lines:
            if line.startswith("- "):
                bullets.append(line[2:].strip())
            elif line.startswith("* "):
                bullets.append(line[2:].strip())
            elif line.startswith("• "):
                bullets.append(line[2:].strip())
        return bullets

    def explain_metrics(self, payload: dict[str, Any]) -> dict[str, Any]:
        api_key = self.config.api_key or os.getenv("OPENROUTER_API_KEY")
        # Model selection is controlled by UI payload.
        # Fallback to default only when payload does not provide one.
        model = payload.get("model") or self.config.model

        if not api_key:
            return {
                "provider": self.config.provider,
                "model": model,
                "status": "not_configured",
                "message": "Set OPENROUTER_API_KEY to enable AI analysis.",
                "bulletpoints": [],
                "input_echo": payload,
            }

        system_prompt, user_prompt = self._build_prompt(payload)
        task = payload.get("task", "analysis")
        temperature = (
            0.7
            if task in ("number_recommendation", "mystic_recommendation")
            else 0.3
        )
        req_payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
        }

        req = request.Request(
            self.config.base_url,
            data=json.dumps(req_payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "http://localhost",
                "X-Title": "AI Mark Six Toolkit",
            },
            method="POST",
        )

        last_exc = None
        body = None
        for attempt in range(3):
            try:
                with request.urlopen(req, timeout=60) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                break
            except (error.HTTPError, error.URLError, OSError) as exc:
                last_exc = exc
                if attempt < 2:
                    time.sleep(0.5 * (attempt + 1))
        if body is None and last_exc is not None:
            if isinstance(last_exc, error.HTTPError):
                detail = last_exc.read().decode("utf-8", "ignore")
                return {
                    "provider": self.config.provider,
                    "model": model,
                    "status": "error",
                    "message": f"AI request failed: HTTP {last_exc.code}",
                    "detail": detail,
                    "bulletpoints": [],
                }
            return {
                "provider": self.config.provider,
                "model": model,
                "status": "error",
                "message": f"AI request failed: {type(last_exc).__name__}",
                "detail": str(last_exc),
                "bulletpoints": [],
            }

        content = (
            body.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
            .strip()
        )

        if payload.get("task") == "mystic_recommendation":
            candidate = content
            if "```json" in candidate:
                start = candidate.find("```json") + 7
                end = candidate.find("```", start)
                candidate = candidate[start:end].strip()
            elif candidate.startswith("```"):
                start = candidate.find("```") + 3
                end = candidate.find("```", start)
                candidate = candidate[start:end].strip()
            parsed_mystic = None
            try:
                parsed_mystic = json.loads(candidate)
            except Exception:
                parsed_mystic = None
            sets_raw = parsed_mystic.get("sets", []) if isinstance(parsed_mystic, dict) else []
            sets_out = []
            for item in sets_raw[:3]:
                if not isinstance(item, dict):
                    continue
                nums = item.get("numbers") or item.get("recommended_numbers")
                if not isinstance(nums, list) or len(nums) != 6:
                    continue
                nums = [int(x) for x in nums if isinstance(x, (int, float)) and 1 <= int(x) <= 49]
                if len(nums) != 6:
                    continue
                expl = item.get("explanation") or item.get("reason") or ""
                sets_out.append({"numbers": sorted(set(nums))[:6], "explanation": str(expl).strip()})
            bullets = [s.get("explanation", "") for s in sets_out if s.get("explanation")]
            return {
                "provider": self.config.provider,
                "model": model,
                "status": "ok",
                "message": "Mystic recommendations generated.",
                "sets": sets_out,
                "raw_text": content,
                "bulletpoints": bullets,
            }

        if payload.get("task") == "number_recommendation":
            parsed_json = None
            candidate = content
            if "```json" in candidate:
                start = candidate.find("```json") + 7
                end = candidate.find("```", start)
                candidate = candidate[start:end].strip()
            elif candidate.startswith("```"):
                start = candidate.find("```") + 3
                end = candidate.find("```", start)
                candidate = candidate[start:end].strip()
            try:
                parsed_json = json.loads(candidate)
            except Exception:
                parsed_json = None

            bullets = self._extract_bullets(content)
            if parsed_json and isinstance(parsed_json.get("analysis_bullets"), list):
                bullets = [b for b in parsed_json["analysis_bullets"] if isinstance(b, str) and b.strip()]
            if not bullets and parsed_json and isinstance(parsed_json.get("reasons"), list):
                bullets = [r for r in parsed_json["reasons"] if isinstance(r, str) and r.strip()]

            return {
                "provider": self.config.provider,
                "model": model,
                "status": "ok",
                "message": "Recommendation generated.",
                "recommendation": parsed_json,
                "raw_text": content,
                "bulletpoints": bullets[:6] if bullets else self._extract_bullets(content),
            }

        bullets = self._extract_bullets(content)
        return {
            "provider": self.config.provider,
            "model": model,
            "status": "ok",
            "message": "Analysis generated.",
            "bulletpoints": bullets,
            "raw_text": content,
        }
