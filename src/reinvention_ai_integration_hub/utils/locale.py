"""Locale utilities for Integration Hub internationalization (i18n).

Central helper for:
  * Resolving the caller's locale from request body / headers.
  * Building the short prompt instruction that tells the LLM which language to
    write user-facing text in (technical JSON/payload stays English).
  * Translating IH-owned fixed strings (journey replies, errors) via an
    embedded message catalog.
  * Mapping fixed status/UI labels to stable translation keys so Canvas can
    localize them (IH keeps emitting the English label as a safe fallback).

Design notes:
  * Supported languages match the Canvas contract: en (default), de, fr, pt,
    cs, hu, zh, it, ja. Regional variants (e.g. ``de-DE``, ``pt-BR``, ``zh-CN``)
    fall back to their base language; unknown locales fall back to English.
  * The catalog is embedded as a Python dict so there is no runtime file IO and
    no path dependency. ``docs/i18n_message_catalog.json`` mirrors this content
    as a hand-off artifact for Canvas / Canvas BFF.

See docs/i18n_analysis.md for the full design.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

# Default / fallback language.
DEFAULT_LOCALE = "en"

# Supported locales, aligned with the Canvas contract (canonical forms).
SUPPORTED_LOCALES: tuple[str, ...] = (
    "en",  # English (default / fallback)
    "de",  # German
    "fr",  # French
    "pt",  # Portuguese
    "cs",  # Czech
    "hu",  # Hungarian
    "zh",  # Chinese
    "it",  # Italian
    "ja",  # Japanese
)

# Map a base language code to the canonical supported locale.
# Regional variants (e.g. de-DE, pt-BR, zh-CN) fall back to their base language.
_BASE_TO_CANONICAL: dict[str, str] = {
    "en": "en",
    "de": "de",
    "fr": "fr",
    "pt": "pt",
    "cs": "cs",
    "hu": "hu",
    "zh": "zh",
    "it": "it",
    "ja": "ja",
}

# Human-readable language names used inside the LLM prompt instruction.
_LOCALE_DISPLAY_NAMES: dict[str, str] = {
    "en": "English",
    "de": "German",
    "fr": "French",
    "pt": "Portuguese",
    "cs": "Czech",
    "hu": "Hungarian",
    "zh": "Chinese",
    "it": "Italian",
    "ja": "Japanese",
}


def _base_lang(locale: str) -> str:
    """Return the lowercase base language of a locale (``de-DE`` -> ``de``)."""
    return (locale or "").replace("_", "-").split("-", 1)[0].strip().lower()


def _canonicalize(raw: str | None) -> str | None:
    """Normalize a single locale token to a canonical supported locale.

    Returns the canonical supported locale (e.g. ``zh-CN``) or ``None`` when the
    token cannot be mapped to a supported language.
    """
    if not raw or not isinstance(raw, str):
        return None

    token = raw.replace("_", "-").strip()
    if not token:
        return None

    parts = token.split("-", 1)
    lang = parts[0].strip().lower()
    region = parts[1].strip().upper() if len(parts) > 1 else ""
    full = f"{lang}-{region}" if region else lang

    # Exact canonical match first (e.g. ``zh-CN``, ``pt-BR``).
    for supported in SUPPORTED_LOCALES:
        if full == supported.lower() or full == supported:
            return supported
    # Base-language fallback (e.g. ``de-DE`` -> ``de``, ``zh`` -> ``zh-CN``).
    return _BASE_TO_CANONICAL.get(lang)


def _parse_accept_language(accept_language: str | None) -> str | None:
    """Return the highest-priority supported locale from an Accept-Language header.

    Parses the standard ``lang;q=weight`` grammar, sorts by descending quality,
    and returns the first token that maps to a supported locale.
    """
    if not accept_language:
        return None

    weighted: list[tuple[float, int, str]] = []
    for index, item in enumerate(accept_language.split(",")):
        piece = item.strip()
        if not piece:
            continue
        lang_part = piece
        quality = 1.0
        if ";" in piece:
            lang_part, _, params = piece.partition(";")
            lang_part = lang_part.strip()
            for param in params.split(";"):
                key, _, value = param.strip().partition("=")
                if key.strip().lower() == "q":
                    try:
                        quality = float(value.strip())
                    except ValueError:
                        quality = 0.0
        if lang_part and lang_part != "*":
            # index keeps original order stable for equal q-values.
            weighted.append((quality, -index, lang_part))

    for _quality, _order, lang_part in sorted(weighted, reverse=True):
        canonical = _canonicalize(lang_part)
        if canonical:
            return canonical
    return None


def resolve_locale(
    body_locale: str | None = None,
    x_locale: str | None = None,
    accept_language: str | None = None,
) -> str:
    """Resolve the effective locale from the three request sources.

    Priority (highest first):
      1. ``locale`` in the request body.
      2. ``x-locale`` header.
      3. ``Accept-Language`` header.
      4. Default English (``en``).

    Unknown / unsupported values are silently ignored in favour of the next
    source, and ultimately the default. Always returns a supported locale.
    """
    for candidate in (
        _canonicalize(body_locale),
        _canonicalize(x_locale),
        _parse_accept_language(accept_language),
    ):
        if candidate:
            return candidate
    return DEFAULT_LOCALE


def is_english(locale: str | None) -> bool:
    """True when the locale is English (no localization work required)."""
    return _base_lang(locale or DEFAULT_LOCALE) == "en"


def build_locale_instruction(locale: str | None) -> str:
    """Return the system-prompt line instructing the LLM which language to use.

    Returns an empty string for English so English prompts are unchanged. The
    instruction is explicit that technical JSON / payload structure and values
    must stay unchanged (English), per the i18n design. Also asks (best-effort)
    that extended-thinking/reasoning content follow the same language, since
    models tend to default internal reasoning to English otherwise.

    The instruction is intentionally forceful so it overrides the implicit
    few-shot language signal from prior conversation turns.  This is critical
    for mid-journey language changes: the user may have started in one language
    and switched to another, so the model must be told explicitly to break the
    established conversation language pattern and switch immediately.
    """
    resolved = resolve_locale(body_locale=locale)
    if is_english(resolved):
        return ""
    name = _LOCALE_DISPLAY_NAMES.get(resolved, resolved)
    return (
        f"IMPORTANT — LANGUAGE OVERRIDE: The user has set their preferred "
        f"language to {name} (locale: {resolved}). You MUST respond entirely "
        f"in {name} from this point forward, even if earlier messages in this "
        f"conversation were in a different language. SWITCH IMMEDIATELY — do "
        f"not continue in any prior language. Every word of your user-facing "
        f"reply must be in {name}. "
        f"Do NOT translate technical content: keep JSON, EXECUTION_PAYLOAD, "
        f"field names, tool names, IDs, and code identifiers exactly as-is in "
        f"English. Respond ONLY in {name} — do not add an English translation, "
        f"restatement, or clarification alongside your reply. If you produce "
        f"extended thinking/reasoning content, also write that reasoning in "
        f"{name} where possible."
    )


def build_locale_switch_reminder(locale: str | None) -> str:
    """Return a strong recency-biased reminder for mid-conversation language switches.

    This is injected near the END of the message list (just before the last
    user message) so the LLM sees it in its recency window.  It overcomes the
    few-shot language pattern established by prior assistant messages in a
    different language.

    Returns an empty string for English.
    """
    resolved = resolve_locale(body_locale=locale)
    if is_english(resolved):
        return ""
    name = _LOCALE_DISPLAY_NAMES.get(resolved, resolved)
    return (
        f"[LANGUAGE SWITCH IN EFFECT] The user has just changed their preferred "
        f"language to {name}. The previous messages in this conversation may be "
        f"in a different language — that is expected. You MUST now respond ONLY "
        f"in {name}. Use the meaning and context from the entire conversation "
        f"history, but produce ALL new user-facing text exclusively in {name}. "
        f"Do NOT continue in the previous conversation language. "
        f"Technical content (JSON, EXECUTION_PAYLOAD, field names, tool names, "
        f"IDs, code) stays in English as always."
    )


# Short synthetic assistant messages used as a "language bridge" to break
# few-shot language inertia when the user switches language mid-conversation.
# Keyed by canonical locale code. English is excluded (no bridge needed).
_LOCALE_BRIDGE_TEXTS: dict[str, str] = {
    "de": "Verstanden. Ich antworte ab jetzt auf Deutsch.",
    "fr": "Compris. Je répondrai désormais en français.",
    "it": "Capito. Continuerò a rispondere in italiano.",
    "pt": "Entendido. Responderei em português a partir de agora.",
    "cs": "Rozumím. Od teď budu odpovídat česky.",
    "hu": "Megértettem. Mostantól magyarul válaszolok.",
    "zh": "明白了。我现在开始用中文回复。",
    "ja": "了解しました。これからは日本語で回答します。",
}


def build_locale_bridge_message(locale: str | None) -> str:
    """Return a short assistant-role sentence in the target language.

    When injected as a synthetic assistant message just before the user's last
    message, this "bridge" breaks the few-shot language inertia from prior
    assistant messages in a different language.  The LLM sees the most recent
    assistant turn in the target language and naturally continues in it.

    Returns an empty string for English or unsupported locales.
    """
    resolved = resolve_locale(body_locale=locale)
    if is_english(resolved):
        return ""
    return _LOCALE_BRIDGE_TEXTS.get(resolved, "")


def detect_previous_locale_from_marker(messages: list) -> str | None:
    """Detect the locale from a stale LANGUAGE OVERRIDE marker in system messages.

    Scans system messages for the old locale directive and extracts the locale
    code.  Returns None if no previous directive is found (conversation started
    fresh or was always in English).
    """
    import re

    _LOCALE_MARKER = "IMPORTANT — LANGUAGE OVERRIDE:"
    _LOCALE_RE = re.compile(r"\(locale:\s*([a-z]{2}(?:-[A-Z]{2})?)\)")

    for msg in messages:
        role = getattr(msg, "role", None) or (msg.get("role") if isinstance(msg, dict) else None)
        if role != "system":
            continue
        content = getattr(msg, "content", None) or (msg.get("content") if isinstance(msg, dict) else None)
        text_segments: list[str] = []
        if isinstance(content, str):
            text_segments = [content]
        elif isinstance(content, list):
            text_segments = [
                block.get("text", "") for block in content if isinstance(block, dict)
            ]
        for text in text_segments:
            if _LOCALE_MARKER in text:
                match = _LOCALE_RE.search(text)
                if match:
                    return match.group(1)
    return None


# ---------------------------------------------------------------------------
# Message catalog (IH-owned translations)
# ---------------------------------------------------------------------------
# Keys map to per-locale templates. ``{placeholder}`` tokens are filled by
# ``t()`` via str.format. English is always present as the ultimate fallback.

CATALOG: dict[str, dict[str, str]] = {
    # -- Agent activity eventMessage labels ---------------------------------
    "agent_activity.context_gathering": {
        "en": "Context Gathering",
        "de": "Kontext wird gesammelt",
        "fr": "Collecte du contexte",
        "it": "Raccolta del contesto",
        "pt": "Coletando contexto",
        "cs": "Shromažďování kontextu",
        "hu": "Kontextus gyűjtése",
        "zh": "正在收集上下文",
        "ja": "コンテキストを収集中",
    },
    "agent_activity.context_gathered": {
        "en": "Context Gathered",
        "de": "Kontext gesammelt",
        "fr": "Contexte collecté",
        "it": "Contesto raccolto",
        "pt": "Contexto coletado",
        "cs": "Kontext shromážděn",
        "hu": "Kontextus összegyűjtve",
        "zh": "已收集上下文",
        "ja": "コンテキストを収集しました",
    },
    "agent_activity.refining": {
        "en": "Refining",
        "de": "Wird verfeinert",
        "fr": "Affinage",
        "it": "Perfezionamento",
        "pt": "Refinando",
        "cs": "Upřesňování",
        "hu": "Finomítás",
        "zh": "正在优化",
        "ja": "調整中",
    },
    "agent_activity.designing_journey": {
        "en": "Designing your journey...",
        "de": "Ihre Reise wird entworfen...",
        "fr": "Conception de votre parcours...",
        "it": "Progettazione del tuo percorso...",
        "pt": "Projetando sua jornada...",
        "cs": "Navrhování vaší cesty...",
        "hu": "Az Ön útjának tervezése...",
        "zh": "正在设计您的旅程...",
        "ja": "ジャーニーを設計中...",
    },
    "agent_activity.plan_ready": {
        "en": "Plan Ready",
        "de": "Plan bereit",
        "fr": "Plan prêt",
        "it": "Piano pronto",
        "pt": "Plano pronto",
        "cs": "Plán připraven",
        "hu": "Terv kész",
        "zh": "计划已就绪",
        "ja": "プラン準備完了",
    },
    "agent_activity.reviewing": {
        "en": "Reviewing",
        "de": "Wird geprüft",
        "fr": "Révision",
        "it": "Revisione",
        "pt": "Revisando",
        "cs": "Kontrola",
        "hu": "Áttekintés",
        "zh": "正在审查",
        "ja": "確認中",
    },
    "agent_activity.approved": {
        "en": "Approved",
        "de": "Genehmigt",
        "fr": "Approuvé",
        "it": "Approvato",
        "pt": "Aprovado",
        "cs": "Schváleno",
        "hu": "Jóváhagyva",
        "zh": "已批准",
        "ja": "承認済み",
    },
    "agent_activity.executing": {
        "en": "Executing",
        "de": "Wird ausgeführt",
        "fr": "Exécution",
        "it": "Esecuzione",
        "pt": "Executando",
        "cs": "Provádění",
        "hu": "Végrehajtás",
        "zh": "正在执行",
        "ja": "実行中",
    },
    "agent_activity.executed": {
        "en": "Executed",
        "de": "Ausgeführt",
        "fr": "Exécuté",
        "it": "Eseguito",
        "pt": "Executado",
        "cs": "Provedeno",
        "hu": "Végrehajtva",
        "zh": "已执行",
        "ja": "実行しました",
    },
    "agent_activity.complete": {
        "en": "Complete",
        "de": "Abgeschlossen",
        "fr": "Terminé",
        "it": "Completato",
        "pt": "Concluído",
        "cs": "Dokončeno",
        "hu": "Kész",
        "zh": "已完成",
        "ja": "完了",
    },
    # -- Agent activity eventStatus labels ----------------------------------
    "agent_activity.status.thinking": {
        "en": "Thinking",
        "de": "Denkt nach",
        "fr": "Réflexion",
        "it": "Elaborazione",
        "pt": "Pensando",
        "cs": "Přemýšlení",
        "hu": "Gondolkodás",
        "zh": "正在思考",
        "ja": "思考中",
    },
    "agent_activity.status.planning": {
        "en": "Planning",
        "de": "Planung",
        "fr": "Planification",
        "it": "Pianificazione",
        "pt": "Planejando",
        "cs": "Plánování",
        "hu": "Tervezés",
        "zh": "正在规划",
        "ja": "計画中",
    },
    "agent_activity.status.awaiting_review": {
        "en": "Awaiting Review",
        "de": "Warte auf Prüfung",
        "fr": "En attente de révision",
        "it": "In attesa di revisione",
        "pt": "Aguardando revisão",
        "cs": "Čeká na kontrolu",
        "hu": "Áttekintésre vár",
        "zh": "等待审查",
        "ja": "レビュー待ち",
    },
    "agent_activity.status.plan_approved": {
        "en": "Plan Approved",
        "de": "Plan genehmigt",
        "fr": "Plan approuvé",
        "it": "Piano approvato",
        "pt": "Plano aprovado",
        "cs": "Plán schválen",
        "hu": "Terv jóváhagyva",
        "zh": "计划已批准",
        "ja": "プラン承認済み",
    },
    "agent_activity.status.executing": {
        "en": "Executing",
        "de": "Wird ausgeführt",
        "fr": "Exécution",
        "it": "Esecuzione",
        "pt": "Executando",
        "cs": "Provádění",
        "hu": "Végrehajtás",
        "zh": "正在执行",
        "ja": "実行中",
    },
    "agent_activity.status.complete": {
        "en": "Complete",
        "de": "Abgeschlossen",
        "fr": "Terminé",
        "it": "Completato",
        "pt": "Concluído",
        "cs": "Dokončeno",
        "hu": "Kész",
        "zh": "已完成",
        "ja": "完了",
    },
    # -- Journey builder fixed replies (IH translates; rendered as chat) -----
    "journey.plan_ready_clarification": {
        "en": (
            "Your plan is ready for approval. Please let me know what you'd like to do:\n\n"
            "• **Execute the plan** — start running all steps\n"
            "• **Review step by step** — walk through each step before execution\n"
            "• **Make amendments** — modify or adjust the plan\n\n"
            "Just say 'execute', 'review', or describe your changes."
        ),
        "de": (
            "Ihr Plan ist zur Genehmigung bereit. Bitte teilen Sie mir mit, was Sie tun möchten:\n\n"
            "• **Den Plan ausführen** — alle Schritte starten\n"
            "• **Schritt für Schritt prüfen** — jeden Schritt vor der Ausführung durchgehen\n"
            "• **Änderungen vornehmen** — den Plan ändern oder anpassen\n\n"
            "Sagen Sie einfach 'ausführen', 'prüfen' oder beschreiben Sie Ihre Änderungen."
        ),
        "fr": (
            "Votre plan est prêt pour approbation. Indiquez-moi ce que vous souhaitez faire :\n\n"
            "• **Exécuter le plan** — lancer toutes les étapes\n"
            "• **Revoir étape par étape** — parcourir chaque étape avant l'exécution\n"
            "• **Apporter des modifications** — modifier ou ajuster le plan\n\n"
            "Dites simplement 'exécuter', 'revoir' ou décrivez vos changements."
        ),
        "it": (
            "Il tuo piano è pronto per l'approvazione. Dimmi cosa vuoi fare:\n\n"
            "• **Esegui il piano** — avvia tutti i passaggi\n"
            "• **Rivedi passo per passo** — esamina ogni passaggio prima dell'esecuzione\n"
            "• **Apporta modifiche** — modifica o adatta il piano\n\n"
            "Puoi dire 'esegui', 'rivedi' oppure descrivere le modifiche."
        ),
        "pt": (
            "Seu plano está pronto para aprovação. Informe o que você deseja fazer:\n\n"
            "• **Executar o plano** — iniciar todas as etapas\n"
            "• **Revisar passo a passo** — percorrer cada etapa antes da execução\n"
            "• **Fazer ajustes** — modificar ou ajustar o plano\n\n"
            "Basta dizer 'executar', 'revisar' ou descrever suas alterações."
        ),
        "cs": (
            "Váš plán je připraven ke schválení. Dejte mi vědět, co chcete udělat:\n\n"
            "• **Spustit plán** — spustit všechny kroky\n"
            "• **Projít krok za krokem** — projít každý krok před spuštěním\n"
            "• **Provést úpravy** — plán upravit nebo doplnit\n\n"
            "Stačí říct 'spustit', 'zkontrolovat' nebo popsat změny."
        ),
        "hu": (
            "A terv jóváhagyásra kész. Kérem, jelezze, mit szeretne tenni:\n\n"
            "• **Terv végrehajtása** — az összes lépés indítása\n"
            "• **Lépésenkénti áttekintés** — minden lépés áttekintése végrehajtás előtt\n"
            "• **Módosítások** — a terv módosítása vagy finomítása\n\n"
            "Mondja, hogy 'végrehajtás', 'áttekintés', vagy írja le a módosításokat."
        ),
        "zh": (
            "您的计划已准备好审批。请告诉我您想执行哪个操作：\n\n"
            "• **执行计划** — 开始运行所有步骤\n"
            "• **逐步审阅** — 执行前逐步查看每个步骤\n"
            "• **修改计划** — 修改或调整计划\n\n"
            "您可以直接说“执行”、“审阅”，或描述您的修改。"
        ),
        "ja": (
            "プランは承認待ちです。次に行う操作を教えてください。\n\n"
            "• **プランを実行** — すべてのステップを開始\n"
            "• **ステップごとに確認** — 実行前に各ステップを確認\n"
            "• **修正する** — プランを変更・調整\n\n"
            "'実行'、'確認'、または変更内容を入力してください。"
        ),
    },
    "journey.plan_approved_next_actions": {
        "en": (
            "Your plan has been approved! To confirm, would you like to:\n\n"
            "• **Review step by step** — walk through each step in detail before execution\n"
            "• **Execute the plan** — start running all steps\n"
            "• **Make amendments** — adjust any steps in the journey\n\n"
            "Please let me know how you'd like to proceed."
        ),
        "de": (
            "Ihr Plan wurde genehmigt. Möchten Sie zur Bestätigung:\n\n"
            "• **Schritt für Schritt prüfen** — jeden Schritt vor der Ausführung im Detail durchgehen\n"
            "• **Den Plan ausführen** — alle Schritte starten\n"
            "• **Änderungen vornehmen** — Schritte in der Journey anpassen\n\n"
            "Bitte teilen Sie mir mit, wie Sie fortfahren möchten."
        ),
        "fr": (
            "Votre plan a été approuvé. Souhaitez-vous maintenant :\n\n"
            "• **Revoir étape par étape** — parcourir chaque étape en détail avant l'exécution\n"
            "• **Exécuter le plan** — lancer toutes les étapes\n"
            "• **Apporter des modifications** — ajuster des étapes du parcours\n\n"
            "Indiquez-moi comment vous souhaitez procéder."
        ),
        "it": (
            "Il tuo piano è stato approvato. Vuoi ora:\n\n"
            "• **Rivedere passo per passo** — esaminare ogni passaggio in dettaglio prima dell'esecuzione\n"
            "• **Eseguire il piano** — avviare tutti i passaggi\n"
            "• **Apportare modifiche** — adattare i passaggi del percorso\n\n"
            "Fammi sapere come desideri procedere."
        ),
        "pt": (
            "Seu plano foi aprovado. Você gostaria de:\n\n"
            "• **Revisar passo a passo** — percorrer cada etapa em detalhe antes da execução\n"
            "• **Executar o plano** — iniciar todas as etapas\n"
            "• **Fazer ajustes** — ajustar etapas da jornada\n\n"
            "Informe como você gostaria de prosseguir."
        ),
        "cs": (
            "Váš plán byl schválen. Chcete nyní:\n\n"
            "• **Projít krok za krokem** — podrobně projít každý krok před spuštěním\n"
            "• **Spustit plán** — spustit všechny kroky\n"
            "• **Provest úpravy** — upravit kroky cesty\n\n"
            "Dejte mi prosím vědět, jak chcete pokračovat."
        ),
        "hu": (
            "A terv jóváhagyva. Szeretné most:\n\n"
            "• **Lépésenként áttekinteni** — minden lépést részletesen áttekinteni a végrehajtás előtt\n"
            "• **Végrehajtani a tervet** — az összes lépést elindítani\n"
            "• **Módosításokat végezni** — a folyamat lépéseit módosítani\n\n"
            "Kérem, jelezze, hogyan szeretne továbblépni."
        ),
        "zh": (
            "您的计划已获批准。您希望现在：\n\n"
            "• **逐步审阅** — 执行前详细查看每个步骤\n"
            "• **执行计划** — 开始运行所有步骤\n"
            "• **修改计划** — 调整旅程中的步骤\n\n"
            "请告诉我您希望如何进行。"
        ),
        "ja": (
            "プランが承認されました。次のいずれかを選んでください。\n\n"
            "• **ステップごとに確認** — 実行前に各ステップを詳しく確認\n"
            "• **プランを実行** — すべてのステップを開始\n"
            "• **修正する** — ジャーニーのステップを調整\n\n"
            "どのように進めるか教えてください。"
        ),
    },
    "journey.approved_clarification": {
        "en": (
            "Your plan is already approved. Please let me know what you'd like to do next:\n\n"
            "• **Execute the plan** — start running all steps\n"
            "• **Review step by step** — walk through each step before execution\n"
            "• **Make amendments** — modify or adjust the plan\n\n"
            "Just say 'execute', 'review', or describe your changes."
        ),
        "de": (
            "Ihr Plan ist bereits genehmigt. Bitte teilen Sie mir mit, was Sie als Nächstes tun möchten:\n\n"
            "• **Den Plan ausführen** — alle Schritte starten\n"
            "• **Schritt für Schritt prüfen** — jeden Schritt vor der Ausführung durchgehen\n"
            "• **Änderungen vornehmen** — den Plan ändern oder anpassen\n\n"
            "Sagen Sie einfach 'ausführen', 'prüfen' oder beschreiben Sie Ihre Änderungen."
        ),
        "fr": (
            "Votre plan est déjà approuvé. Dites-moi ce que vous souhaitez faire ensuite :\n\n"
            "• **Exécuter le plan** — lancer toutes les étapes\n"
            "• **Revoir étape par étape** — parcourir chaque étape avant l'exécution\n"
            "• **Apporter des modifications** — modifier ou ajuster le plan\n\n"
            "Dites simplement 'exécuter', 'revoir' ou décrivez vos changements."
        ),
        "it": (
            "Il tuo piano è già approvato. Dimmi cosa vuoi fare adesso:\n\n"
            "• **Esegui il piano** — avvia tutti i passaggi\n"
            "• **Rivedi passo per passo** — esamina ogni passaggio prima dell'esecuzione\n"
            "• **Apporta modifiche** — modifica o adatta il piano\n\n"
            "Puoi dire 'esegui', 'rivedi' oppure descrivere le modifiche."
        ),
        "pt": (
            "Seu plano já está aprovado. Informe o que você deseja fazer agora:\n\n"
            "• **Executar o plano** — iniciar todas as etapas\n"
            "• **Revisar passo a passo** — percorrer cada etapa antes da execução\n"
            "• **Fazer ajustes** — modificar ou ajustar o plano\n\n"
            "Basta dizer 'executar', 'revisar' ou descrever suas alterações."
        ),
        "cs": (
            "Váš plán je již schválen. Dejte mi vědět, co chcete udělat dál:\n\n"
            "• **Spustit plán** — spustit všechny kroky\n"
            "• **Projít krok za krokem** — projít každý krok před spuštěním\n"
            "• **Provést úpravy** — plán upravit nebo doplnit\n\n"
            "Stačí říct 'spustit', 'zkontrolovat' nebo popsat změny."
        ),
        "hu": (
            "A terv már jóváhagyott. Kérem, jelezze, mit szeretne tenni most:\n\n"
            "• **Terv végrehajtása** — az összes lépés indítása\n"
            "• **Lépésenkénti áttekintés** — minden lépés áttekintése végrehajtás előtt\n"
            "• **Módosítások** — a terv módosítása vagy finomítása\n\n"
            "Mondja, hogy 'végrehajtás', 'áttekintés', vagy írja le a módosításokat."
        ),
        "zh": (
            "您的计划已获批准。请告诉我您接下来想执行哪个操作：\n\n"
            "• **执行计划** — 开始运行所有步骤\n"
            "• **逐步审阅** — 执行前逐步查看每个步骤\n"
            "• **修改计划** — 修改或调整计划\n\n"
            "您可以直接说“执行”、“审阅”，或描述您的修改。"
        ),
        "ja": (
            "プランはすでに承認されています。次に行う操作を教えてください。\n\n"
            "• **プランを実行** — すべてのステップを開始\n"
            "• **ステップごとに確認** — 実行前に各ステップを確認\n"
            "• **修正する** — プランを変更・調整\n\n"
            "'実行'、'確認'、または変更内容を入力してください。"
        ),
    },
    "journey.decision_recorded": {
        "en": "Decision recorded — {decision} for step {step_id}.",
        "de": "Entscheidung erfasst — {decision} für Schritt {step_id}.",
        "fr": "Décision enregistrée — {decision} pour l'étape {step_id}.",
        "it": "Decisione registrata — {decision} per il passaggio {step_id}.",
        "pt": "Decisão registrada — {decision} para a etapa {step_id}.",
        "cs": "Rozhodnutí zaznamenáno — {decision} pro krok {step_id}.",
        "hu": "Döntés rögzítve — {decision} a(z) {step_id} lépéshez.",
        "zh": "已记录决定 — 步骤 {step_id}：{decision}。",
        "ja": "決定を記録しました — ステップ {step_id} は {decision} です。",
    },
    "journey.decision_failed": {
        "en": "Failed to record step decision: {detail}. Please try again.",
        "de": "Schrittentscheidung konnte nicht erfasst werden: {detail}. Bitte erneut versuchen.",
        "fr": "Échec de l'enregistrement de la décision : {detail}. Veuillez réessayer.",
        "it": "Impossibile registrare la decisione del passaggio: {detail}. Riprova.",
        "pt": "Falha ao registrar a decisão da etapa: {detail}. Tente novamente.",
        "cs": "Nepodařilo se zaznamenat rozhodnutí kroku: {detail}. Zkuste to prosím znovu.",
        "hu": "A lépés döntésének rögzítése sikertelen: {detail}. Kérjük, próbálja újra.",
        "zh": "无法记录步骤决定：{detail}。请重试。",
        "ja": "ステップの決定を記録できませんでした: {detail}。もう一度お試しください。",
    },
    "journey.phase_output_error": {
        "en": "Sorry, I encountered an error while retrieving the phase output data. Please try again.",
        "de": "Entschuldigung, beim Abrufen der Phasenausgabedaten ist ein Fehler aufgetreten. Bitte erneut versuchen.",
        "fr": "Désolé, une erreur s'est produite lors de la récupération des données de sortie de phase. Veuillez réessayer.",
        "it": "Spiacenti, si è verificato un errore durante il recupero dei dati di output della fase. Riprova.",
        "pt": "Desculpe, ocorreu um erro ao recuperar os dados de saída da fase. Tente novamente.",
        "cs": "Omlouvám se, při načítání výstupních dat fáze došlo k chybě. Zkuste to prosím znovu.",
        "hu": "Sajnálom, hiba történt a fázis kimeneti adatainak lekérése közben. Kérjük, próbálja újra.",
        "zh": "抱歉，检索阶段输出数据时出错。请重试。",
        "ja": "申し訳ありません。フェーズ出力データの取得中にエラーが発生しました。もう一度お試しください。",
    },
    "journey.phase_output_empty": {
        "en": "I couldn't find specific output data for your query. The execution may still be in progress.",
        "de": "Ich konnte keine spezifischen Ausgabedaten für Ihre Anfrage finden. Die Ausführung läuft möglicherweise noch.",
        "fr": "Je n'ai pas trouvé de données de sortie spécifiques pour votre requête. L'exécution est peut-être encore en cours.",
        "it": "Non ho trovato dati di output specifici per la tua richiesta. L'esecuzione potrebbe essere ancora in corso.",
        "pt": "Não encontrei dados de saída específicos para sua consulta. A execução ainda pode estar em andamento.",
        "cs": "Nepodařilo se mi najít konkrétní výstupní data pro váš dotaz. Provádění možná stále probíhá.",
        "hu": "Nem találtam konkrét kimeneti adatokat a lekérdezéséhez. A végrehajtás még folyamatban lehet.",
        "zh": "我找不到与您的查询相关的具体输出数据。执行可能仍在进行中。",
        "ja": "お問い合わせに対する具体的な出力データが見つかりませんでした。実行がまだ進行中の可能性があります。",
    },
    "journey.ppt.declined": {
        "en": "Understood. I won't generate the PPT now. You can ask me again any time during execution.",
        "de": "Verstanden. Ich erstelle die PPT jetzt nicht. Sie können mich jederzeit während der Ausführung erneut fragen.",
        "fr": "Compris. Je ne générerai pas le PPT maintenant. Vous pouvez me le redemander à tout moment pendant l'exécution.",
        "it": "Capito. Non genererò il PPT ora. Puoi chiedermelo di nuovo in qualsiasi momento durante l'esecuzione.",
        "pt": "Entendido. Não vou gerar o PPT agora. Você pode me pedir novamente a qualquer momento durante a execução.",
        "cs": "Rozumím. PPT nyní nevygeneruji. Můžete mě o to znovu požádat kdykoli během provádění.",
        "hu": "Értettem. Most nem készítem el a PPT-t. A végrehajtás során bármikor újra kérheti tőlem.",
        "zh": "明白了。我现在不会生成 PPT。您可以在执行过程中随时再次要求我。",
        "ja": "承知しました。今はPPTを生成しません。実行中はいつでも再度ご依頼いただけます。",
    },
    "journey.ppt.proceeding": {
        "en": "Got it! Proceeding with {format} generation now.",
        "de": "Verstanden! Ich starte jetzt die Erstellung von {format}.",
        "fr": "C'est noté ! Je lance maintenant la génération de {format}.",
        "it": "Perfetto! Procedo ora con la generazione di {format}.",
        "pt": "Entendido! Iniciando a geração de {format} agora.",
        "cs": "Rozumím! Nyní pokračuji s generováním {format}.",
        "hu": "Rendben! Most folytatom a(z) {format} létrehozásával.",
        "zh": "好的！现在开始生成{format}。",
        "ja": "了解しました。{format} の生成を開始します。",
    },
    "journey.all_steps_complete": {
        "en": "All {count} steps have completed. Generating your {format} now...",
        "de": "Alle {count} Schritte sind abgeschlossen. Ihr {format} wird jetzt erstellt...",
        "fr": "Les {count} étapes sont terminées. Génération de votre {format} en cours...",
        "it": "Tutti i {count} passaggi sono stati completati. Sto generando il tuo {format}...",
        "pt": "Todas as {count} etapas foram concluídas. Gerando seu {format} agora...",
        "cs": "Všech {count} kroků bylo dokončeno. Nyní generuji váš {format}...",
        "hu": "Mind a(z) {count} lépés befejeződött. Most létrehozom a(z) {format} fájlt...",
        "zh": "全部 {count} 个步骤已完成。正在生成您的{format}...",
        "ja": "{count} 個のステップがすべて完了しました。{format} を生成しています...",
    },
    "journey.format.document": {
        "en": "document",
        "de": "Dokument",
        "fr": "document",
        "it": "documento",
        "pt": "documento",
        "cs": "dokument",
        "hu": "dokumentum",
        "zh": "文档",
        "ja": "ドキュメント",
    },
    "journey.format.presentation": {
        "en": "presentation",
        "de": "Präsentation",
        "fr": "présentation",
        "it": "presentazione",
        "pt": "apresentação",
        "cs": "prezentace",
        "hu": "prezentáció",
        "zh": "演示文稿",
        "ja": "プレゼンテーション",
    },
    "journey.post_exec.success_banner": {
        "en": "All journey steps have been executed successfully!",
        "de": "Alle Journey-Schritte wurden erfolgreich ausgeführt!",
        "fr": "Toutes les étapes du parcours ont été exécutées avec succès !",
        "it": "Tutti i passaggi del percorso sono stati eseguiti con successo!",
        "pt": "Todas as etapas da jornada foram executadas com sucesso!",
        "cs": "Všechny kroky cesty byly úspěšně provedeny!",
        "hu": "A folyamat minden lépése sikeresen végrehajtásra került!",
        "zh": "所有旅程步骤均已成功执行！",
        "ja": "すべてのジャーニーステップが正常に実行されました！",
    },
    "journey.post_exec.question.presentation_or_document": {
        "en": "Would you like me to generate a presentation or document summarizing this entire transformation journey?",
        "de": "Möchten Sie, dass ich eine Präsentation oder ein Dokument zur Zusammenfassung dieser gesamten Transformationsreise erstelle?",
        "fr": "Souhaitez-vous que je génère une présentation ou un document résumant l'ensemble de ce parcours de transformation ?",
        "it": "Vuoi che generi una presentazione o un documento che riassuma l'intero percorso di trasformazione?",
        "pt": "Você gostaria que eu gerasse uma apresentação ou um documento resumindo toda esta jornada de transformação?",
        "cs": "Přejete si, abych vygeneroval prezentaci nebo dokument shrnující celou tuto transformační cestu?",
        "hu": "Szeretné, hogy készítsek egy prezentációt vagy dokumentumot, amely összefoglalja ezt a teljes transzformációs folyamatot?",
        "zh": "您希望我生成一份演示文稿或文档来总结整个转型旅程吗？",
        "ja": "この変革ジャーニー全体を要約したプレゼンテーションまたはドキュメントを生成しましょうか？",
    },
    "journey.post_exec.question.comprehensive_deck": {
        "en": "Would you like me to generate a comprehensive presentation deck summarizing this entire transformation journey?",
        "de": "Möchten Sie, dass ich ein umfassendes Präsentationsdeck zur Zusammenfassung dieser gesamten Transformationsreise erstelle?",
        "fr": "Souhaitez-vous que je génère un support de présentation complet résumant l'ensemble de ce parcours de transformation ?",
        "it": "Vuoi che generi un deck di presentazione completo che riassuma l'intero percorso di trasformazione?",
        "pt": "Você gostaria que eu gerasse um deck de apresentação abrangente resumindo toda esta jornada de transformação?",
        "cs": "Přejete si, abych vytvořil komplexní prezentační sadu shrnující celou tuto transformační cestu?",
        "hu": "Szeretné, hogy készítsek egy átfogó prezentációs anyagot, amely összefoglalja ezt a teljes transzformációs folyamatot?",
        "zh": "您希望我生成一份全面的演示文稿来总结整个转型旅程吗？",
        "ja": "この変革ジャーニー全体を要約した包括的なプレゼンテーション資料を生成しましょうか？",
    },
    "journey.post_exec.option.generate_ppt": {
        "en": "Generate PPT",
        "de": "PPT generieren",
        "fr": "Générer le PPT",
        "it": "Genera PPT",
        "pt": "Gerar PPT",
        "cs": "Vygenerovat PPT",
        "hu": "PPT létrehozása",
        "zh": "生成 PPT",
        "ja": "PPT を生成",
    },
    "journey.post_exec.option.generate_word": {
        "en": "Generate Word",
        "de": "Word generieren",
        "fr": "Générer Word",
        "it": "Genera Word",
        "pt": "Gerar Word",
        "cs": "Vygenerovat Word",
        "hu": "Word létrehozása",
        "zh": "生成 Word",
        "ja": "Word を生成",
    },
    "journey.post_exec.option.no_thanks": {
        "en": "No, Thank You",
        "de": "Nein, danke",
        "fr": "Non, merci",
        "it": "No, grazie",
        "pt": "Não, obrigado",
        "cs": "Ne, děkuji",
        "hu": "Nem, köszönöm",
        "zh": "不，谢谢",
        "ja": "いいえ、結構です",
    },
    "journey.post_exec.option.yes_generate_ppt": {
        "en": "Yes, Generate PPT",
        "de": "Ja, PPT generieren",
        "fr": "Oui, générer le PPT",
        "it": "Sì, genera PPT",
        "pt": "Sim, gerar PPT",
        "cs": "Ano, vygenerovat PPT",
        "hu": "Igen, PPT létrehozása",
        "zh": "是的，生成 PPT",
        "ja": "はい、PPT を生成",
    },
    "journey.decision.approved": {
        "en": "approved",
        "de": "genehmigt",
        "fr": "approuvé",
        "it": "approvato",
        "pt": "aprovado",
        "cs": "schváleno",
        "hu": "jóváhagyva",
        "zh": "已批准",
        "ja": "承認",
    },
    "journey.decision.rejected": {
        "en": "rejected",
        "de": "abgelehnt",
        "fr": "rejeté",
        "it": "rifiutato",
        "pt": "rejeitado",
        "cs": "zamítnuto",
        "hu": "elutasítva",
        "zh": "已拒绝",
        "ja": "却下",
    },
    "ask_mode.off_topic_refusal": {
        "en": "I am Reinvention AI. I can help with topics like enterprise products, solutions, assets, services, technology, and learning. Could you rephrase your question around one of these areas?",
        "de": "Ich bin Reinvention AI. Ich kann bei Themen wie Unternehmensprodukten, Loesungen, Assets, Services, Technologie und Lernen helfen. Koennten Sie Ihre Frage bitte auf einen dieser Bereiche beziehen?",
        "fr": "Je suis Reinvention AI. Je peux vous aider sur des sujets tels que les produits d'entreprise, les solutions, les actifs, les services, la technologie et l'apprentissage. Pouvez-vous reformuler votre question autour de l'un de ces domaines ?",
        "it": "Sono Reinvention AI. Posso aiutarti su temi come prodotti aziendali, soluzioni, asset, servizi, tecnologia e apprendimento. Potresti riformulare la tua domanda su uno di questi ambiti?",
        "pt": "Eu sou a Reinvention AI. Posso ajudar com temas como produtos empresariais, solucoes, ativos, servicos, tecnologia e aprendizado. Voce poderia reformular sua pergunta em uma dessas areas?",
        "cs": "Jsem Reinvention AI. Mohu pomoci s tematy jako podnikove produkty, reseni, aktiva, sluzby, technologie a vzdelavani. Muzete prosim svou otazku preformulovat na jednu z techto oblasti?",
        "hu": "A Reinvention AI vagyok. Tudok segiteni olyan temakban, mint a vallalati termekek, megoldasok, eszkozok, szolgaltatasok, technologia es tanulas. At tudna fogalmazni a kerdeset ezen teruletek egyiken?",
        "zh": "我是 Reinvention AI。我可以帮助处理企业产品、解决方案、资产、服务、技术和学习等主题。您可以围绕这些领域之一重新表述您的问题吗？",
        "ja": "私は Reinvention AI です。企業向け製品、ソリューション、アセット、サービス、テクノロジー、学習に関するトピックを支援できます。これらのいずれかの領域に沿って質問を言い換えていただけますか。",
    },
    # -- Error codes --------------------------------------------------------
    "error.internal": {
        "en": "An internal error occurred. Please try again later.",
        "de": "Ein interner Fehler ist aufgetreten. Bitte versuchen Sie es später erneut.",
        "fr": "Une erreur interne s'est produite. Veuillez réessayer plus tard.",
        "it": "Si è verificato un errore interno. Riprova più tardi.",
        "pt": "Ocorreu um erro interno. Tente novamente mais tarde.",
        "cs": "Došlo k interní chybě. Zkuste to prosím později.",
        "hu": "Belső hiba történt. Kérjük, próbálja újra később.",
        "zh": "发生内部错误。请稍后重试。",
        "ja": "内部エラーが発生しました。後でもう一度お試しください。",
    },
    "error.invalid_trace_id": {
        "en": "trace_id must be a valid UUID format (e.g., 123e4567-e89b-12d3-a456-426614174000)",
        "de": "trace_id muss ein gültiges UUID-Format haben (z. B. 123e4567-e89b-12d3-a456-426614174000)",
        "fr": "trace_id doit être un UUID valide (p. ex., 123e4567-e89b-12d3-a456-426614174000)",
        "it": "trace_id deve avere un formato UUID valido (es. 123e4567-e89b-12d3-a456-426614174000)",
        "pt": "trace_id deve estar em um formato UUID válido (ex.: 123e4567-e89b-12d3-a456-426614174000)",
        "cs": "trace_id musí mít platný formát UUID (např. 123e4567-e89b-12d3-a456-426614174000)",
        "hu": "A trace_id értékének érvényes UUID formátumúnak kell lennie (pl. 123e4567-e89b-12d3-a456-426614174000)",
        "zh": "trace_id 必须是有效的 UUID 格式（例如 123e4567-e89b-12d3-a456-426614174000）",
        "ja": "trace_id は有効な UUID 形式である必要があります (例: 123e4567-e89b-12d3-a456-426614174000)",
    },
    "error.invalid_transaction_id": {
        "en": "x-transactionId must be a valid UUID format (e.g., 123e4567-e89b-12d3-a456-426614174000)",
        "de": "x-transactionId muss ein gültiges UUID-Format haben (z. B. 123e4567-e89b-12d3-a456-426614174000)",
        "fr": "x-transactionId doit être un UUID valide (p. ex., 123e4567-e89b-12d3-a456-426614174000)",
        "it": "x-transactionId deve avere un formato UUID valido (es. 123e4567-e89b-12d3-a456-426614174000)",
        "pt": "x-transactionId deve estar em um formato UUID válido (ex.: 123e4567-e89b-12d3-a456-426614174000)",
        "cs": "x-transactionId musí mít platný formát UUID (např. 123e4567-e89b-12d3-a456-426614174000)",
        "hu": "Az x-transactionId értékének érvényes UUID formátumúnak kell lennie (pl. 123e4567-e89b-12d3-a456-426614174000)",
        "zh": "x-transactionId 必须是有效的 UUID 格式（例如 123e4567-e89b-12d3-a456-426614174000）",
        "ja": "x-transactionId は有効な UUID 形式である必要があります (例: 123e4567-e89b-12d3-a456-426614174000)",
    },
    "error.product_caller_too_long": {
        "en": "x-productCaller must be at most {max} characters",
        "de": "x-productCaller darf höchstens {max} Zeichen lang sein",
        "fr": "x-productCaller ne doit pas dépasser {max} caractères",
        "it": "x-productCaller deve contenere al massimo {max} caratteri",
        "pt": "x-productCaller deve ter no máximo {max} caracteres",
        "cs": "x-productCaller může mít nejvýše {max} znaků",
        "hu": "Az x-productCaller legfeljebb {max} karakter hosszú lehet",
        "zh": "x-productCaller 最多只能包含 {max} 个字符",
        "ja": "x-productCaller は最大 {max} 文字までです",
    },
    "error.invalid_product_caller": {
        "en": "x-productCaller can only contain alphanumeric characters, hyphens, and underscores",
        "de": "x-productCaller darf nur alphanumerische Zeichen, Bindestriche und Unterstriche enthalten",
        "fr": "x-productCaller ne peut contenir que des caractères alphanumériques, des tirets et des traits de soulignement",
        "it": "x-productCaller può contenere solo caratteri alfanumerici, trattini e trattini bassi",
        "pt": "x-productCaller só pode conter caracteres alfanuméricos, hifens e sublinhados",
        "cs": "x-productCaller může obsahovat pouze alfanumerické znaky, pomlčky a podtržítka",
        "hu": "Az x-productCaller csak alfanumerikus karaktereket, kötőjeleket és aláhúzásokat tartalmazhat",
        "zh": "x-productCaller 只能包含字母数字字符、连字符和下划线",
        "ja": "x-productCaller には英数字、ハイフン、アンダースコアのみ使用できます",
    },
    # -- Agent activity eventMessage: awaiting review label -----------------
    "agent_activity.review_plan": {
        "en": "Review your plan",
        "de": "Überprüfen Sie Ihren Plan",
        "fr": "Passez votre plan en revue",
        "it": "Rivedi il tuo piano",
        "pt": "Revise seu plano",
        "cs": "Zkontrolujte svůj plán",
        "hu": "Tekintse át a tervét",
        "zh": "审查您的计划",
        "ja": "プランを確認してください",
    },
    # -- Journey lifecycle event messages (execution service) ---------------
    "journey_lifecycle.journey_run_started": {
        "en": "Starting execution of {total_steps} steps (max {max_concurrent} concurrent)",
        "de": "Ausführung von {total_steps} Schritten wird gestartet (max. {max_concurrent} gleichzeitig)",
        "fr": "Démarrage de l'exécution de {total_steps} étapes (max {max_concurrent} simultanées)",
        "it": "Avvio dell'esecuzione di {total_steps} passaggi (max {max_concurrent} simultanei)",
        "pt": "Iniciando execução de {total_steps} etapas (máx. {max_concurrent} simultâneas)",
        "cs": "Spouštění {total_steps} kroků (max. {max_concurrent} současně)",
        "hu": "{total_steps} lépés végrehajtásának indítása (max. {max_concurrent} egyidejűleg)",
        "zh": "正在启动 {total_steps} 个步骤的执行（最多 {max_concurrent} 个并发）",
        "ja": "{total_steps} ステップの実行を開始しています（最大 {max_concurrent} 件同時実行）",
    },
    "journey_lifecycle.journey_run_completed": {
        "en": "Execution completed successfully",
        "de": "Ausführung erfolgreich abgeschlossen",
        "fr": "Exécution terminée avec succès",
        "it": "Esecuzione completata con successo",
        "pt": "Execução concluída com sucesso",
        "cs": "Provádění úspěšně dokončeno",
        "hu": "A végrehajtás sikeresen befejeződött",
        "zh": "执行已成功完成",
        "ja": "実行が正常に完了しました",
    },
    "journey_lifecycle.journey_run_failed": {
        "en": "Execution failed",
        "de": "Ausführung fehlgeschlagen",
        "fr": "Échec de l'exécution",
        "it": "Esecuzione non riuscita",
        "pt": "Falha na execução",
        "cs": "Provádění selhalo",
        "hu": "A végrehajtás sikertelen",
        "zh": "执行失败",
        "ja": "実行に失敗しました",
    },
}


def t(key: str, locale: str | None = DEFAULT_LOCALE, **params: object) -> str:
    """Translate a catalog ``key`` into ``locale`` and fill ``params``.

    Falls back to the base language, then English, then the raw key. Formatting
    failures degrade gracefully to the unformatted template so a bad param never
    breaks the user-facing stream.
    """
    resolved = resolve_locale(body_locale=locale)
    entry = CATALOG.get(key)
    if not entry:
        logger.warning("[i18n] missing catalog key: %s", key)
        template = key
    else:
        template = (
            entry.get(resolved)
            or entry.get(_base_lang(resolved))
            or entry.get(DEFAULT_LOCALE)
            or key
        )
    if not params:
        return template
    try:
        return template.format(**params)
    except (KeyError, IndexError, ValueError):
        logger.warning("[i18n] failed to format key=%s locale=%s", key, resolved)
        return template


# ---------------------------------------------------------------------------
# Fixed status/UI label -> stable key mapping
# ---------------------------------------------------------------------------
# Lets planning_orchestrator attach an ``eventMessageKey`` / ``eventStatusKey``
# to each activity event without changing every call site. IH keeps emitting the
# English label; Canvas translates the key.

_MESSAGE_LABEL_TO_KEY: dict[str, str] = {
    "Context Gathering": "agent_activity.context_gathering",
    "Context Gathered": "agent_activity.context_gathered",
    "Refining": "agent_activity.refining",
    "Plan Ready": "agent_activity.plan_ready",
    "Reviewing": "agent_activity.reviewing",
    "Approved": "agent_activity.approved",
    "Executing": "agent_activity.executing",
    "Executed": "agent_activity.executed",
    "Complete": "agent_activity.complete",
    "Review your plan": "agent_activity.review_plan",
    # Identity: when the key itself is passed as eventMessage
    "agent_activity.review_plan": "agent_activity.review_plan",
    "agent_activity.context_gathering": "agent_activity.context_gathering",
    "agent_activity.context_gathered": "agent_activity.context_gathered",
    "agent_activity.refining": "agent_activity.refining",
    "agent_activity.designing_journey": "agent_activity.designing_journey",
    "agent_activity.plan_ready": "agent_activity.plan_ready",
    "agent_activity.reviewing": "agent_activity.reviewing",
    "agent_activity.approved": "agent_activity.approved",
    "agent_activity.executing": "agent_activity.executing",
    "agent_activity.executed": "agent_activity.executed",
    "agent_activity.complete": "agent_activity.complete",
}

_STATUS_LABEL_TO_KEY: dict[str, str] = {
    "Thinking": "agent_activity.status.thinking",
    "Planning": "agent_activity.status.planning",
    "Awaiting Review": "agent_activity.status.awaiting_review",
    "Plan Approved": "agent_activity.status.plan_approved",
    "Executing": "agent_activity.status.executing",
    "Complete": "agent_activity.status.complete",
}


def event_message_key(label: str | None) -> str | None:
    """Return the stable translation key for an eventMessage label, or None."""
    if not label:
        return None
    return _MESSAGE_LABEL_TO_KEY.get(label)


def event_status_key(label: str | None) -> str | None:
    """Return the stable translation key for an eventStatus label, or None."""
    if not label:
        return None
    return _STATUS_LABEL_TO_KEY.get(label)


def translate_event_message(label: str | None, locale: str | None) -> str | None:
    """Translate an eventMessage label into ``locale`` using the catalog.

    If no catalog key exists for the label, returns the original label unchanged
    so the English fallback is always preserved.
    """
    if not label:
        return label
    key = _MESSAGE_LABEL_TO_KEY.get(label)
    if not key:
        return label
    return t(key, locale)


def translate_event_status(label: str | None, locale: str | None) -> str | None:
    """Translate an eventStatus label into ``locale`` using the catalog.

    If no catalog key exists for the label, returns the original label unchanged.
    """
    if not label:
        return label
    key = _STATUS_LABEL_TO_KEY.get(label)
    if not key:
        return label
    return t(key, locale)
