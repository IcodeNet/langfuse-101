import courseGuide from "../README.md?raw";
import platformSetup from "../../00a-platform-setup/README.md?raw";
import localLangfuse from "../../00b-langfuse-local-setup/README.md?raw";
import lesson01 from "../../01-minimal-span/README.md?raw";
import lesson02 from "../../02-trace-openai-call/README.md?raw";
import lesson03 from "../../03-context-propagation/README.md?raw";
import lesson04 from "../../04-basic-tracing/README.md?raw";
import lesson05 from "../../05-llm-instrumentation/README.md?raw";
import lesson06 from "../../06-prompt-management/README.md?raw";
import lesson07 from "../../07-prompt-templates-labels/README.md?raw";
import lesson08 from "../../08-tool-calling/README.md?raw";
import lesson09 from "../../09-langchain-integration/README.md?raw";
import lesson10 from "../../10-multi-agent-systems/README.md?raw";
import lesson11 from "../../11-hierarchical-guardrails/README.md?raw";
import lesson12 from "../../12-evaluations-scores/README.md?raw";
import lesson13 from "../../13-ci-validation-gating/README.md?raw";
import lesson14 from "../../14-evaluation/README.md?raw";
import lesson15 from "../../15-sessions-users-production/README.md?raw";
import capstonePrep from "../../docs/capstone-prep.md?raw";
import courseStory from "../../docs/course-story.md?raw";
import scorerSetupWorkshop from "../../docs/evaluation/scorer-setup-workshop.md?raw";
import scorerSetupCheckpoint from "../../docs/evaluation/scorer-setup-checkpoint.md?raw";
import lesson16 from "../../16-user-feedback-loop/README.md?raw";
import lesson17 from "../../17-financebench-evaluation/README.md?raw";
import lesson18 from "../../18-librechat-langfuse-actions/README.md?raw";
import ticketProject from "../../99-ticket-project/README.md?raw";

export const readmeContentByLessonId = {
    guide: courseGuide,
    platform: platformSetup,
    local: localLangfuse,
    "01": lesson01,
    "02": lesson02,
    "03": lesson03,
    "04": lesson04,
    "05": lesson05,
    "06": lesson06,
    "07": lesson07,
    "08": lesson08,
    "09": lesson09,
    "10": lesson10,
    "11": lesson11,
    "12": lesson12,
    "13": lesson13,
    "14": lesson14,
    "15": lesson15,
    story: courseStory,
    prep: capstonePrep,
    "workshop-scorer": scorerSetupWorkshop,
    "workshop-scorer-checkpoint": scorerSetupCheckpoint,
    "16": lesson16,
    "17": lesson17,
    "18": lesson18,
    "99": ticketProject,
};