"""Centralized multi-page navigation definitions for the AMG-DM Phase 15 dashboard."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class NavItem:
    slug: str
    path: str
    title: str
    short_label: str
    subtitle: str


NAV_ITEMS: Tuple[NavItem, ...] = (
    NavItem("overview", "/", "Factory Overview", "Factory Overview", "Shop-floor capacity, orders, baseline simulation & utilization KPIs"),
    NavItem("genome", "/genome", "Manufacturing Genome", "Genome Graph", "Interactive Phase 6 Knowledge Graph, compatibility & precedence routes"),
    NavItem("ml", "/ml", "ML Predictions", "ML Predictions", "Phase 10 selected regression inference, feature checks & model limits"),
    NavItem("scheduling", "/scheduling", "Scheduling & Gantt", "Scheduling", "FCFS, SPT, EDD, Priority & Phase 11 GA schedule Gantt explorer"),
    NavItem("nsga2", "/nsga2", "NSGA-II Pareto", "NSGA-II Pareto", "Multi-objective trade-offs: Makespan, Tardiness, Cost & Energy"),
    NavItem("disruptions", "/disruptions", "Disruption Simulation", "Disruptions", "Phase 13 stored scenarios & interactive breakdown simulation"),
    NavItem("rescheduling", "/rescheduling", "Selective Rescheduling", "Rescheduling", "Phase 14 Full vs Graph-Guided Selective Schedule Repair comparison"),
    NavItem("explainability", "/explainability", "Decision Explainability", "Explainability", "Traceable ML importance, machine choices, impacts, & Pareto reasons"),
    NavItem("experiments", "/experiments", "Research Experiments", "Experiments", "Cross-phase empirical synthesis & Central Hypothesis Evaluation"),
    NavItem("reports", "/reports", "Report Generation", "Reports & Export", "Download verified CSV, Markdown, HTML & PDF research reports"),
)

NAV_BY_SLUG = {item.slug: item for item in NAV_ITEMS}
