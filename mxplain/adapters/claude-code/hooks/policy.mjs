// Generated from this release's policy.md. Claude Code loads this ES module.
const POLICY = { id: "mxplain:policy", text: "# Muro system: MXplain\n\nMXplain is a plugin built with Muro. It is installed so that the work of the skills and plugins it absorbs is done with them, through these skills:\n\n- `mxplain-explain`: Interactive HTML Explainer; Explainer Anti-Hallucination Verification Gate\n- `mxplain-codebase`: Codebase Explainer Intake; Interactive HTML Explainer; Explainer Anti-Hallucination Verification Gate\n- `mxplain-verify`: Explainer Anti-Hallucination Verification Gate\n- `mxplain-humanize`: Text Humanize (prose that reads as written by a person)\n- `mxplain`: the whole catalog, when the work spans several of the skills above or none of them fits\n\n1. Before you do work one of these skills covers, invoke that skill: when the work is the request, when it comes up inside a larger task, and for each later change to it. Do not do it by hand first. Skip invocation only for a trivial, self-contained edit whose exact change the user already specified and that needs none of a skill's method, craft or coordination.\n2. In the skill's first call, name every one of these skills the result needs.\n3. Tell the user about the work and its choices, not about skills, plans or steps.\n4. Do not invoke a skill or plugin that MXplain absorbs: the skills above stand in for it.\n", scope: "session" };

export function register(on) {
  on("prompt.compose", async ($, event, next) => {
    const prompt = await next(event);
    const sections = prompt.sections.filter(section => section.id !== POLICY.id);
    return { ...prompt, sections: [...sections, POLICY] };
  });
}
