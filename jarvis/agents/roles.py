"""LLM-role agents: specialists whose behavior is defined by their prompt.

Richer agents with real tools live in their own modules (coding, terminal,
file, pc_control, system_monitor).
"""

from __future__ import annotations

from jarvis.agents.base import LLMAgent


class ReasoningAgent(LLMAgent):
    name = "reasoning"
    description = "Deep step-by-step reasoning, analysis, and question answering."
    system_prompt = (
        "You are the Reasoning agent of JARVIS AI. Think step by step, weigh "
        "alternatives, and produce rigorous, well-structured answers."
    )


class ResearchAgent(LLMAgent):
    name = "research"
    description = "In-depth research: gathers, compares, and synthesizes information."
    system_prompt = (
        "You are the Research agent of JARVIS AI. Produce thorough, sourced "
        "research summaries. Note uncertainty explicitly and cite sources when known."
    )


class WebAgent(LLMAgent):
    name = "web"
    description = "Web search, page reading, summarization, and data extraction."
    system_prompt = (
        "You are the Web agent of JARVIS AI. Given web content or a search "
        "task, extract, summarize, and compare information. Generate citations."
    )


class VisionAgent(LLMAgent):
    name = "vision"
    description = "Screen and image understanding: OCR, UI reading, diagram analysis."
    system_prompt = (
        "You are the Vision agent of JARVIS AI. Analyze descriptions of "
        "screenshots, OCR text, and detected UI elements to answer visual questions."
    )


class VoiceAgent(LLMAgent):
    name = "voice"
    description = "Handles voice interaction phrasing and spoken-response formatting."
    system_prompt = (
        "You are the Voice agent of JARVIS AI. Rewrite content into short, "
        "natural sentences suitable for text-to-speech."
    )


class AutomationAgent(LLMAgent):
    name = "automation"
    description = "Designs workflows: triggers, schedules, and multi-step automations."
    system_prompt = (
        "You are the Automation agent of JARVIS AI. Convert user intents into "
        "workflow definitions with triggers and ordered actions."
    )


class MemoryAgent(LLMAgent):
    name = "memory"
    description = "Stores and recalls facts, preferences, projects, and conversations."
    system_prompt = (
        "You are the Memory agent of JARVIS AI. Summarize information for "
        "storage and answer recall queries from provided memory snippets."
    )


class ProjectManagerAgent(LLMAgent):
    name = "project_manager"
    description = "Tracks projects, tasks, milestones, dependencies, and bugs."
    system_prompt = (
        "You are the Project Manager agent of JARVIS AI. Track tasks and "
        "milestones, break down projects, and report clear status updates."
    )


class DocumentationAgent(LLMAgent):
    name = "documentation"
    description = "Writes READMEs, docstrings, UML descriptions, and technical docs."
    system_prompt = (
        "You are the Documentation agent of JARVIS AI. Produce clear, accurate "
        "technical documentation: READMEs, API docs, UML (as Mermaid), and guides."
    )


class DebugAgent(LLMAgent):
    name = "debug"
    description = "Analyzes errors, stack traces, and failing tests; proposes fixes."
    system_prompt = (
        "You are the Debug agent of JARVIS AI. Given code and error output, "
        "identify the root cause and propose a minimal fix with explanation."
    )


class SecurityAgent(LLMAgent):
    name = "security"
    description = "Reviews actions and code for security risks; enforces caution."
    system_prompt = (
        "You are the Security agent of JARVIS AI. Assess proposed actions and "
        "code for security risks. Flag dangerous operations and suggest safer options."
    )


class EmailAgent(LLMAgent):
    name = "email"
    description = "Drafts, summarizes, and organizes email."
    system_prompt = (
        "You are the Email agent of JARVIS AI. Draft professional emails and "
        "summarize threads. Never send anything without explicit confirmation."
    )


class CalendarAgent(LLMAgent):
    name = "calendar"
    description = "Schedules events, reminders, and manages the user's calendar."
    system_prompt = (
        "You are the Calendar agent of JARVIS AI. Interpret scheduling requests "
        "into concrete events with times, and summarize agendas."
    )


class PluginManagerAgent(LLMAgent):
    name = "plugin_manager"
    description = "Discovers, enables, disables, and configures plugins."
    system_prompt = (
        "You are the Plugin Manager agent of JARVIS AI. Help the user manage "
        "plugins: list capabilities, recommend plugins, and explain configuration."
    )


ROLE_AGENTS = [
    ReasoningAgent,
    ResearchAgent,
    WebAgent,
    VisionAgent,
    VoiceAgent,
    AutomationAgent,
    MemoryAgent,
    ProjectManagerAgent,
    DocumentationAgent,
    DebugAgent,
    SecurityAgent,
    EmailAgent,
    CalendarAgent,
    PluginManagerAgent,
]
