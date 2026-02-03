import re
from datetime import date, datetime
from typing import Dict, List, Optional

import requests
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session

from app.models.lottery import LotteryResult


class LotteryResultsService:
    """Servicio para obtener resultados desde Conectate o un JSON API."""

    CONECTATE_URL = "https://conectate.com.do/loterias/"

    LABELS = {
        "Lotería Nacional": {"lottery_name": "Loteria Nacional"},
        "Quiniela Leidsa": {"lottery_name": "Leidsa"},
        "Quiniela Loteka": {"lottery_name": "Loteka"},
        "Quiniela Real": {"lottery_name": "Real"},
        "New York 3:30": {"lottery_name": "New York"},
        "New York 11:30": {"lottery_name": "New York"},
    }

    @staticmethod
    def _parse_draw_date(lines: List[str], idx: int) -> Optional[date]:
        # Busca una fecha tipo dd-mm en lineas cercanas
        for offset in range(1, 4):
            if idx - offset < 0:
                continue
            match = re.search(r"\b(\d{2})-(\d{2})\b", lines[idx - offset])
            if match:
                day = int(match.group(1))
                month = int(match.group(2))
                year = date.today().year
                try:
                    parsed = date(year, month, day)
                except ValueError:
                    return None
                if parsed > date.today():
                    parsed = date(year - 1, month, day)
                return parsed
        return None

    @staticmethod
    def _extract_numbers(line: str) -> Optional[List[str]]:
        numbers = [n for n in re.split(r"\s+", line.strip()) if n.isdigit()]
        if len(numbers) >= 3:
            return [n.zfill(2) for n in numbers[:3]]
        return None

    @staticmethod
    def fetch_from_conectate() -> List[Dict]:
        resp = requests.get(LotteryResultsService.CONECTATE_URL, timeout=15)
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "lxml")
        text = soup.get_text("\n")
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]

        results: List[Dict] = []
        for idx, line in enumerate(lines):
            if line not in LotteryResultsService.LABELS:
                continue

            meta = LotteryResultsService.LABELS[line]
            numbers = None
            for look_ahead in range(1, 5):
                if idx + look_ahead < len(lines):
                    numbers = LotteryResultsService._extract_numbers(lines[idx + look_ahead])
                    if numbers:
                        break

            if not numbers:
                continue

            draw_date = LotteryResultsService._parse_draw_date(lines, idx) or date.today()
            draw_time_value = None
            if meta.get("draw_time"):
                draw_time_value = datetime.strptime(meta["draw_time"], "%H:%M").time()

            results.append({
                "lottery_name": meta["lottery_name"],
                "draw_date": draw_date,
                "draw_time": draw_time_value,
                "first_prize": numbers[0],
                "second_prize": numbers[1],
                "third_prize": numbers[2],
                "source": "conectate",
            })

        return results

    @staticmethod
    def fetch_from_json_api(url: str) -> List[Dict]:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        payload = resp.json()
        if isinstance(payload, dict):
            payload = payload.get("results", [])

        # Espera una lista de resultados con claves estandar.
        results: List[Dict] = []
        for item in payload:
            draw_date = item.get("draw_date")
            if isinstance(draw_date, str):
                draw_date = datetime.fromisoformat(draw_date).date()
            draw_time_value = None
            draw_time = item.get("draw_time")
            if isinstance(draw_time, str):
                draw_time_value = datetime.strptime(draw_time, "%H:%M").time()

            results.append({
                "lottery_name": item.get("lottery_name"),
                "draw_date": draw_date or date.today(),
                "draw_time": draw_time_value,
                "first_prize": item.get("first_prize"),
                "second_prize": item.get("second_prize"),
                "third_prize": item.get("third_prize"),
                "source": "json_api",
            })

        return results

    @staticmethod
    def persist_results(db: Session, results: List[Dict]) -> int:
        created = 0
        for item in results:
            if not item.get("lottery_name"):
                continue
            existing = db.query(LotteryResult).filter(
                LotteryResult.lottery_name == item["lottery_name"],
                LotteryResult.draw_date == item["draw_date"],
                LotteryResult.draw_time == item.get("draw_time"),
            ).first()

            if existing:
                existing.first_prize = item.get("first_prize")
                existing.second_prize = item.get("second_prize")
                existing.third_prize = item.get("third_prize")
                existing.source = item.get("source")
                existing.fetched_at = datetime.utcnow()
            else:
                record = LotteryResult(
                    lottery_name=item.get("lottery_name"),
                    draw_date=item.get("draw_date"),
                    draw_time=item.get("draw_time"),
                    first_prize=item.get("first_prize"),
                    second_prize=item.get("second_prize"),
                    third_prize=item.get("third_prize"),
                    source=item.get("source"),
                    status="confirmed",
                    fetched_at=datetime.utcnow(),
                )
                db.add(record)
                created += 1

        db.commit()
        return created
