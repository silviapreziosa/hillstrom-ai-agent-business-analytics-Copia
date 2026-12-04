# Individual AI Project - Reflection

Silvia Preziosa (3242208)

At the beginning of this project, I believed that working effectively with AI meant giving clear instructions and obtaining accurate results. I gradually realized that the greater challenge was knowing when to question those results, especially when they appeared convincing. This experience changed not only how I approach AI-assisted analysis, but also how I understand my responsibility as an analyst.

I used OpenCode to study the causal effects of email-marketing campaigns in the Hillstrom experiment, focusing on visits, conversions, and spending. My initial goal was to understand how an AI agent could support a rigorous business analysis. I defined analytical expectations, reviewed the agent's decisions, and examined its outputs. However, the most valuable insights came from investigating what went wrong rather than simply interpreting the final estimates.

Two mistakes particularly challenged my assumptions. A probability-versus-percentage-point labeling error distorted the apparent magnitude of a treatment effect, even though the underlying calculation was correct. Another error presented a descriptive spending decomposition as evidence of a causal mechanism. These experiences taught me that numerical accuracy alone does not guarantee a reliable conclusion. The meaning assigned to a number can be just as consequential as the number itself.

Verification also challenged my understanding of trust. Some automated checks appeared successful despite being unable to detect important mistakes. I learned that a passing test is meaningful only if it can actually identify an incorrect result. Independent computational checks and a fresh-session analysis revealed weaknesses that the agent's own verification had missed. This made me realize that trust should be earned through evidence, not inferred from a convincing explanation or a successful execution.

Rather than treating mistakes as isolated incidents, I wanted to understand whether their lessons could improve future performance. I translated earlier failures into reusable instructions and verification procedures, then compared the original agent with a codified version on an evaluation subset. Although their final estimates were consistent, both approaches revealed limitations. Because the split was retrospective and the revised agent reused an established pipeline, I could not claim that better instructions alone explained the differences. This taught me to question not only the agent's conclusions, but also the strength of the evidence supporting my own.

Ultimately, the project changed my definition of efficiency. Producing an answer quickly has little value if its interpretation cannot be trusted. I now see verification, critical thinking, and transparency not as obstacles to efficiency, but as conditions for meaningful analytical work.

My most important lesson is that delegating analysis does not mean delegating judgment. In future projects, I will use AI as a powerful collaborator while remaining responsible for questioning assumptions, investigating failures, and deciding which conclusions deserve to influence real business decisions.
