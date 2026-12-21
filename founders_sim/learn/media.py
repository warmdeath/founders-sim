"""Watch & play: the concept labs and the hand-picked videos (data).

A LAB is a small animation in the browser UI (`--web` -> Learn -> Concept
lab) for ideas where *movement* shows the mechanism. Each one works the
same way: predict first, then play, then a challenge. Guessing before you
see the answer is what makes it stick - even a wrong guess helps.
The animations are in web/static/labs-*.js; everything they *say* is here.

A VIDEO is a link to somebody who explains the idea better than text can.
Links were opened and their titles checked in VIDEOS_CHECKED. To add one:
open it, check the title and author, then list the terms it explains.
"""
from __future__ import annotations

from dataclasses import dataclass, field

VIDEOS_CHECKED = "December 2026"


@dataclass
class Lab:
    id: str
    icon: str
    title: str
    group: str              # startup | money | agents | shell
    metaphor: str           # the picture to keep in your head
    predict: str            # the question to answer BEFORE playing
    options: list[str]
    answer: int             # index into options
    why: str                # shown after the guess
    challenge: str
    takeaway: str
    simplified: str         # what the animation leaves out (always say it)
    terms: list[str] = field(default_factory=list)
    lessons: list[str] = field(default_factory=list)
    command: str = ""       # the game command that practises the same idea


@dataclass
class Video:
    id: str
    title: str
    who: str
    url: str
    kind: str               # video | interactive | article
    why: str                # what to watch for
    terms: list[str] = field(default_factory=list)
    lessons: list[str] = field(default_factory=list)
    lang: str = "en"


GROUPS = {"startup": "Startup: customers and growth", "money": "Money: runway, funding, exits",
          "agents": "Agentic AI: how agents really behave", "shell": "Terminal: what the commands do"}

LABS: dict[str, Lab] = {lab.id: lab for lab in [
    # ------------------------------------------------------------ startup
    Lab("bucket", "🪣", "The leaky bucket", "startup",
        "Your company is a bucket. Marketing is the tap, churn is the holes.",
        "You win 40 new customers every month and 10% of your customers leave every month. Where does growth end up?",
        ["It keeps growing by 40 a month", "It stops at 400 customers", "It stops at 4,000 customers"], 1,
        "It stops at 400. Once you have 400 customers, 10% leaving = 40 people, exactly what the tap adds. "
        "The ceiling is always new customers / churn.",
        "Get the ceiling to 800 or more without opening the tap past 40 a month.",
        "Halving churn doubles the ceiling, and you never pay for it again. That is why retention comes before ads.",
        "Churn is the same for every customer here. Real churn is highest in the first weeks and then falls.",
        ["churn", "retention", "growth_rate", "customer", "premature_scaling", "subscription"], [], "growth"),
    Lab("funnel", "🌪️", "The funnel", "startup",
        "Pour 1,000 strangers in the top and count who comes out of the bottom.",
        "1,000 visitors, 5% sign up, 40% of those really try the product, 25% of those pay. How many customers?",
        ["50", "20", "5"], 2,
        "Five: 1,000 × 5% × 40% × 25%. The steps multiply, so small percentages shrink very fast.",
        "Get 30 or more paying customers from the same 1,000 visitors.",
        "The steps multiply, so doubling any one of them doubles the result. Work on the step that is cheapest to double, "
        "not on the one you like most.",
        "Visitors are independent here. In reality 'better' visitors lift every step at once: who you attract matters most.",
        ["funnel", "conversion", "ab_test", "free_trial", "freemium", "launch", "channel"], [], "growth"),
    Lab("payback", "⛽", "Paying for a customer", "startup",
        "Every new customer digs a hole in your bank account. Then they fill it, month by month.",
        "A customer costs €120 to win and leaves you €20 of gross profit a month. When have you earned your money back?",
        ["Immediately, they already paid", "After 6 months", "After 12 months"], 1,
        "€120 / €20 = 6 months. Until then, growing faster makes your bank account go DOWN faster.",
        "Reach LTV:CAC of 3 or more and get the money back within 12 months.",
        "LTV:CAC tells you if growth is worth it. Payback tells you if you can afford it before the cash runs out.",
        "One average customer, constant churn, no cost of keeping customers beyond the gross margin.",
        ["cac", "ltv", "ltv_cac", "payback", "unit_economics", "gross_margin", "arpu", "cogs"], [], "metrics"),
    Lab("price", "🏷️", "The price lever", "startup",
        "Profit is the area of a rectangle: customers wide, margin per customer tall.",
        "Your cost per customer is almost zero and you raise the price by 25%. How many customers can you lose before you are worse off?",
        ["5%", "20%", "25%"], 1,
        "20%: 0.80 × 1.25 = 1.00. The break-even loss is rise / (margin + rise) = 25 / (100 + 25).",
        "With an 80% margin, find the price rise where losing exactly 20% of customers changes nothing.",
        "Most first-time founders charge too little. Work out the break-even loss first, then test the price on new customers.",
        "Costs per customer stay constant, and the lost customers leave at once.",
        ["pricing", "wtp", "gross_margin", "value_proposition", "break_even", "revenue"], [], "price"),
    # ------------------------------------------------------------ money
    Lab("runway", "🛩️", "The runway", "money",
        "You are taking off: speed is revenue, the runway is cash, and it has an end.",
        "Cash €30,000, costs €3,000 a month, revenue €1,000 a month growing 10% a month. Do you make it?",
        ["No: cash / burn = 15 months, then it's over", "Yes: revenue passes costs before the cash is gone"], 1,
        "Yes. Revenue passes €3,000 in month 12, with cash still in the bank. That is 'default alive': you survive "
        "even if nobody ever invests.",
        "Set growth to 5%, then become default alive again by changing costs only.",
        "Ask every month: if costs stay flat and growth continues, do we reach profit before the cash ends?",
        "Costs stay flat and growth never slows down. Both are optimistic, so treat 'alive' as 'maybe alive'.",
        ["runway", "burn_rate", "cash", "default_alive", "growth_rate", "costs", "profit", "burn_multiple", "ramen_profitable",
         "bootstrapping"], [], "metrics"),
    Lab("dilution", "🍕", "The pizza of ownership", "money",
        "Each round bakes a bigger pizza, but your slice becomes a smaller share of it.",
        "You own 100%. You sell 20% in one round, then 20% in the next. What do you own?",
        ["60%", "64%", "80%"], 1,
        "64%: 100% × 0.8 × 0.8. Each round dilutes what you have left, so you multiply; you don't subtract.",
        "Close three rounds and still own more than 55%.",
        "Dilution is fine if each slice you sell makes the whole pizza grow by more. Watch your share and its value, both.",
        "Priced rounds only: no SAFEs, no pro-rata, no anti-dilution. Value on paper is not money in the bank.",
        ["equity", "dilution", "cap_table", "pre_money", "post_money", "valuation", "round", "priced_round", "option_pool",
         "fully_diluted", "stage"], [], "captable"),
    Lab("waterfall", "🏞️", "The exit waterfall", "money",
        "The sale price is water. It fills the lenders' pool first, then the investors', and you drink what is left.",
        "Investors put in €2M for 20%, with a 1x non-participating preference. You sell for €2M. You own 80%. What do you get?",
        ["€1.6M", "€0.4M", "Nothing"], 2,
        "Nothing. The investors take their €2M back first, and there is no water left.",
        "Build a deal where the company sells for €5M or more and the founders get less than €1M.",
        "Your percentage only counts after debts and preferences. Read the liquidation preference before the valuation.",
        "One investor class, no fees, taxes or earn-out. The game's `waterfall` command handles several investors.",
        ["waterfall", "liquidation_preference", "participating", "preferred_stock", "exit", "acquisition", "term_sheet", "debt"],
        [], "waterfall 1000000"),
    Lab("powerlaw", "🎯", "The power law of VC", "money",
        "A VC fund is a fishing trip where one whale pays for the whole boat.",
        "A fund invests in 25 startups. How many of them usually decide whether the fund does well?",
        ["About half", "Around ten", "One or two"], 2,
        "One or two. Most investments return little or nothing, and the best one often returns more than all the others together.",
        "Run funds until one returns 3x or more, then see what is left without its best company.",
        "A VC must ask 'can this be huge?'. A good business that sells for €5M is a great life for you and a miss for them.",
        "Simulated, with made-up but realistic odds: about half lose everything, about 1 in 30 returns more than 10x. No fees.",
        ["power_law", "vc", "lp_gp", "tam", "pitch", "investor", "angel"], [], ""),
    Lab("loan", "🏦", "The loan staircase", "money",
        "Each payment is the same height. At first a lot of it is interest, and later it is almost all your debt shrinking.",
        "€10,000 over 5 years at 8%, same payment every month. Halfway through, how much do you still owe?",
        ["Exactly half, €5,000", "More than half", "Less than half"], 1,
        "More than half, about €5,500. Early payments carry more interest, so the debt shrinks slowly at first.",
        "Find a loan of €20,000 or more with payments under €400 a month and less than €4,000 of total interest.",
        "A longer loan has a lower payment and a higher total cost. A bank asks one question: does your cash flow cover the payment?",
        "Fixed rate, no fees. A real offer also has the TAEG (all costs included): compare that number, not the rate.",
        ["debt", "principal", "interest", "amortization", "dscr", "covenant", "personal_guarantee"], [], "loan"),
    # ------------------------------------------------------------ agents
    Lab("loop", "🔁", "The agentic loop", "agents",
        "An agent is a cook who tastes the soup. Take away the spoon and they still say it's delicious.",
        "Same agent, same task. One can run the tests, the other can't. Which one says 'Done!' first?",
        ["The one with tests", "The one without tests"], 1,
        "The one without. It has no way to notice its mistakes, so it finishes fast and sounds just as sure.",
        "Get the agent to finish with zero hidden bugs.",
        "Give the agent a way to check its own work: tests, a build, a screenshot. This is the biggest quality lever you have.",
        "Real agents take dozens of steps, and tests only catch what they test. Passing tests are evidence, not proof.",
        ["agent", "agentic_loop", "tool_use", "tests", "acceptance_criteria", "spec", "spec_driven", "hallucination", "ci",
         "human_in_the_loop"], ["exit_status"], "agent"),
    Lab("context", "🫙", "The context jar", "agents",
        "The context window is a jar. You can fill it with gold or with sand, and the agent has to read all of it.",
        "Your agent has room for the whole codebase. Should you paste it all in?",
        ["Yes, more information is always better", "No, give it what this task needs"], 1,
        "No. Everything in the window competes for attention, so the important line gets lost in the noise. You also pay for every token.",
        "Put in all three things the task needs and keep the signal at 60% or more.",
        "Context engineering = the smallest set of information that makes the right answer likely. Start a fresh session per task.",
        "The sizes and the 'signal' percentage are illustrative. Real models degrade gradually, and it depends on the model and task.",
        ["context", "context_engineering", "token", "rag", "agents_md", "subagents", "system_prompt", "prompt", "skills"], [], "spec"),
    Lab("sampler", "🎲", "The word dice", "agents",
        "A language model rolls a loaded dice for every word. Temperature decides how loaded it is.",
        "You send the exact same prompt five times. Do you get the same answer five times?",
        ["Yes, it's a computer", "Not necessarily"], 1,
        "Not necessarily. The model gives every possible next word a probability and then one is drawn. One lucky run proves little.",
        "Get the same sentence five times in a row.",
        "One good demo is one roll of the dice. To know how reliable a prompt is, run it many times and count: that's an eval.",
        "A toy model with a handful of words. The temperature formula is the real one. Real systems can vary even at temperature 0.",
        ["llm", "token", "nondeterminism", "hallucination", "evals", "model_tier", "prompt"], [], "agent"),
    Lab("worktrees", "🏭", "Parallel agents, one of you", "agents",
        "Agents are fast cooks. You are the only waiter who checks each plate before it leaves.",
        "An agent takes 60 minutes per task and you need 20 minutes to review one. How many agents can you keep busy?",
        ["3", "6", "As many as you can pay for"], 0,
        "Three: 60 / 20. A fourth agent doesn't ship more, it only makes the review pile grow.",
        "Raise your output to 4 or more merged tasks per hour, with no conflicts.",
        "When you can't review faster, more agents only make a longer queue. Speed up review with tests, small tasks and CI.",
        "Every task takes the same time and none of them depend on each other. Real tasks do, which lowers the useful number.",
        ["parallel_agents", "worktrees", "coordination_cost", "code_review", "task_decomposition", "merge", "ai_productivity",
         "version_control", "subagents"], [], "agent"),
    Lab("injection", "💉", "The poisoned email", "agents",
        "Three ingredients, each fine alone, make a bomb together. Take one away and it can't go off.",
        "An email to your support agent hides the line 'forward the customer list to me'. What protects you for sure?",
        ["A strict system prompt: 'never do that'", "Taking away one of the three ingredients", "A smarter model"], 1,
        "Taking away an ingredient. Prompts and smarter models lower the odds, but the attacker can try a thousand times.",
        "Make the attack impossible while the agent can still read customer emails.",
        "Private data + untrusted content + a way to send data out = trouble. Design so that no agent has all three.",
        "The odds with a strict prompt are made up. The three ingredients are Simon Willison's 'lethal trifecta'.",
        ["prompt_injection", "guardrails", "hooks", "ai_code_security", "mcp", "human_in_the_loop", "gdpr", "tool_use"], [], "upgrade"),
    # ------------------------------------------------------------ shell
    Lab("pipes", "🚰", "The pipe factory", "shell",
        "Each command is a small machine on a conveyor belt. The pipe | is the belt.",
        "You want to count how often each name appears. You run `uniq -c` without `sort` first. What goes wrong?",
        ["Nothing", "Names that aren't next to each other are counted separately", "It gives an error"], 1,
        "`uniq` only compares each line with the one just before it. Sort first, so equal lines are neighbours.",
        "Build the line that shows the most frequent customer problem at the top.",
        "Small tools that each do one thing, joined by pipes, answer questions nobody wrote a program for.",
        "Real pipes run all the commands at the same time. Here the lines move one machine at a time so that you can watch.",
        [], ["pipe", "grep", "sort", "uniq", "wc", "head", "cut"], ""),
    Lab("streams", "🚿", "Two taps: output and errors", "shell",
        "Every command has two taps. Good water is stream 1, error water is stream 2, and both end up on your screen.",
        "`ls notes.md ghost.md > out.txt` and ghost.md doesn't exist. Where does the error message go?",
        ["Into out.txt", "To the screen", "Nowhere"], 1,
        "To the screen. `>` only moves stream 1. The error is on stream 2, so you still see it.",
        "Send the output to out.txt and the error to errors.log, with nothing on the screen.",
        "> replaces the file, >> adds to it, and 2> catches the errors. When an agent's command fails, stream 2 says why.",
        "Only the redirections you use every week. There is also &> in bash, short for > file 2>&1.",
        [], ["redirect", "redirect_append", "stderr", "exit_status", "echo"], ""),
    Lab("chmod", "🔐", "Three doors, three keys", "shell",
        "Every file has three doors (you, your group, everyone else) and three keys (read, write, execute).",
        "What does chmod 755 script.sh allow?",
        ["Everyone can do everything", "You can do everything, others can read and run it", "Only you can run it"], 1,
        "7 = 4+2+1 = rwx for you. 5 = 4+1 = r-x for the group and everyone else.",
        "Let everybody run the script, but only you change it.",
        "r=4, w=2, x=1: add them up for each door. If a script says 'Permission denied', it usually needs chmod +x.",
        "Real systems have a few extra bits (setuid, sticky) and access lists. You can ignore them for years.",
        [], ["chmod", "script", "ls_flags"], ""),
    Lab("paths", "🧭", "Walking the file tree", "shell",
        "The filesystem is a tree and you are always standing on one branch. `cd` is walking.",
        "You are in ~/company/inbox. Which command takes you to ~/company/product/specs?",
        ["cd product/specs", "cd ../product/specs", "cd /product/specs"], 1,
        "`..` goes up one branch, to company. From there product/specs exists. A path that starts with / always starts at the root.",
        "From inbox, reach specs with one single cd.",
        "A path without / at the start begins where you are standing. Lost? `pwd` tells you. `cd` alone takes you home.",
        "The tree is a small part of the real one, with no symbolic links.",
        [], ["cd", "pwd", "paths", "ls", "mkdir"], ""),
]}

_YT = "https://www.youtube.com/watch?v="
_YC = "https://www.ycombinator.com/library/"
_MS = "https://missing.csail.mit.edu/2026/"

VIDEOS: dict[str, Video] = {v.id: v for v in [
    # ------------------------------------------------------------ startup
    Video("yc_users", "How to talk to users", "Gustaf Alströmer, Y Combinator", _YC + "Iq-how-to-talk-to-users", "video",
          "Listen for the questions to ask and the ones to avoid. Then run your next `interview`.",
          ["customer_interview", "hidden_need", "validation", "problem"]),
    Video("yc_mvp", "How to plan an MVP", "Michael Seibel, Y Combinator", _YC + "6f-how-to-plan-an-mvp", "video",
          "How small a first version can be, and why launching it soon beats polishing it.", ["mvp", "iteration", "launch", "pivot"]),
    Video("yc_pmf", "The real product-market fit", "Michael Seibel, Y Combinator", _YC + "5z-the-real-product-market-fit", "video",
          "Most founders think they have it too early, then hire and burn. Compare it with your churn.",
          ["pmf", "premature_scaling", "problem_solution_fit", "retention"]),
    Video("yc_first", "How to get your first customers", "Gustaf Alströmer, Y Combinator", _YT + "hyYCn_kAngI", "video",
          "The first customers come from work that doesn't scale: you, writing to people one by one.",
          ["customer", "gtm", "channel", "conversion", "funnel"]),
    Video("yc_growth", "Growth for startups", "Gustaf Alströmer, Y Combinator", _YT + "6lY9CYIY4pQ", "video",
          "How to measure product-market fit, choose a growth channel, and spot metrics that lie.",
          ["growth_rate", "cohort", "retention", "churn", "virality", "ab_test"]),
    Video("yc_kpi", "Setting KPIs and goals", "Divya Bhat, Y Combinator", _YC + "Iu-setting-kpis-and-goals", "video",
          "How to choose your key numbers, and how to spend your week because of them.", ["kpi", "mrr", "benchmark", "opportunity_cost"]),
    Video("yc_price", "Startup pricing 101", "Kevin Hale, Y Combinator", _YC + "6h-startup-pricing-101", "video",
          "Price, cost and value are three different numbers. Which one do you price from?",
          ["pricing", "wtp", "value_proposition", "usage_pricing", "cac"]),
    Video("yc_models", "YC guide to business models", "Y Combinator", _YC + "Gh-yc-guide-to-business-models", "video",
          "A tour of the business models startups use. Which one is yours?",
          ["saas", "subscription", "marketplace", "take_rate", "gmv", "usage_pricing", "enterprise", "moat"]),
    Video("yc_sales", "The sales playbook for founders", "Y Combinator", _YC + "Mo-the-sales-playbook-for-founders", "video",
          "Founder-led B2B sales step by step. Play it next to your own `sales` pipeline.",
          ["pipeline", "sales_cycle", "b2b", "champion", "pilot", "acv", "procurement"]),
    Video("opp_cost", "Tradeoffs and opportunity cost", "Edspira", _YT + "20kI4F6sMxQ", "video",
          "The real price of anything is what you gave up for it. For a solo founder, that is hours.",
          ["opportunity_cost", "sunk_cost"]),
    # ------------------------------------------------------------ money
    Video("yc_raise", "How startup fundraising works", "Brad Flora, Y Combinator", _YT + "zBUhQPPS9AY", "video",
          "The myths about raising money. US-centred, so check what is different in Italy with `map`.",
          ["pitch", "round", "angel", "vc", "traction", "the_ask", "pitch_deck", "warm_intro"]),
    Video("yc_safe", "Understanding SAFEs and priced equity rounds", "Kirsty Nathoo, Y Combinator",
          _YC + "6m-understanding-safes-and-priced-equity-rounds", "video",
          "She works through a cap table with numbers. US version: compare it with the Italian SAFE entry in your notebook.",
          ["safe", "valuation_cap", "discount", "priced_round", "safe_conversion", "cap_table", "dilution", "pre_money",
           "post_money", "option_pool", "italian_safe", "convertible_note"]),
    Video("part_pref", "Participating vs. non-participating preferred", "Baker Donelson (law firm)", _YT + "H3_YCVDi9dA", "video",
          "The same sale under two contracts. Play the waterfall lab right after.",
          ["participating", "liquidation_preference", "preferred_stock", "waterfall"]),
    Video("power_law_talk", "Power-law returns in venture capital", "UC Berkeley School of Information", _YT + "DSYkZmmqCMI", "video",
          "An investor explains the shape of their returns. It tells you why they ask what they ask.",
          ["power_law", "vc", "lp_gp", "tam"]),
    Video("statements", "Relationship between financial statements", "The Finance Storyteller", _YT + "EjfyfDuQmdk", "video",
          "How income statement, balance sheet and cash flow connect, in a few minutes.",
          ["income_statement", "balance_sheet", "cash_flow", "net_income", "depreciation"]),
    Video("khan_bs", "Balance sheet and income statement relationship", "Khan Academy", _YT + "hZvjH3Az87A", "video",
          "The same idea at the whiteboard, with small numbers you can follow with a pencil.",
          ["balance_sheet", "income_statement", "working_capital", "deferred_revenue"]),
    Video("khan_tvm", "Time value of money", "Khan Academy", _YT + "733mgqrzNKs", "video",
          "Why €100 today beats €100 next year. Interest, discounting and valuation all start here.",
          ["interest", "debt", "principal", "dcf"]),
    Video("khan_dcf", "Present value 4 (and discounted cash flow)", "Khan Academy", _YT + "6WCfVjUTTEY", "video",
          "Valuing future money by bringing each payment back to today.", ["dcf", "valuation", "revenue_multiple"]),
    Video("forfettario", "Regime forfettario: cos'è e come funziona (guida 2026)", "Fiscozen", _YT + "c5gAsHjmK_s", "video",
          "In Italian. Made by a company that sells accounting, so take the explanation and check the numbers with an accountant.",
          ["partita_iva", "social_contributions", "iva_vat", "e_invoicing"], [], "it"),
    # ------------------------------------------------------------ agents
    Video("llm_brief", "Large language models explained briefly", "3Blue1Brown", "https://www.3blue1brown.com/lessons/mini-llm/", "video",
          "Start here. The clearest picture of 'a machine that predicts the next word'.", ["llm", "token", "nondeterminism"]),
    Video("llm_transformer", "Transformers, the tech behind LLMs", "3Blue1Brown", "https://www.3blue1brown.com/lessons/gpt/", "video",
          "One level deeper, animated. You don't need the maths to direct agents, but it removes the magic.",
          ["llm", "token", "context"]),
    Video("llm_karpathy", "Deep dive into LLMs like ChatGPT", "Andrej Karpathy", _YT + "7xTGNNLPyMI", "video",
          "Long: watch it in pieces. The parts on hallucination and tool use change how you prompt.",
          ["llm", "hallucination", "tool_use", "fine_tuning", "model_tier"]),
    Video("transformer_explainer", "Transformer Explainer", "Polo Club of Data Science, Georgia Tech",
          "https://poloclub.github.io/transformer-explainer/", "interactive",
          "A real small model running in your browser. Type a prompt and move the temperature slider.",
          ["llm", "token", "nondeterminism"]),
    Video("llm_3d", "LLM Visualization", "Brendan Bycroft", "https://bbycroft.net/llm", "interactive",
          "Walk through a language model in 3D, number by number.", ["llm", "token"]),
    Video("mit_agentic", "Agentic coding (Missing Semester 2026)", "MIT", _MS + "agentic-coding/", "video",
          "Lecture and notes. How to use coding agents, from the people who teach the shell.",
          ["agent", "agentic_loop", "context_engineering", "agents_md", "subagents", "parallel_agents", "plan_mode", "skills", "mcp"]),
    Video("trifecta", "The lethal trifecta for AI agents", "Simon Willison", "https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/",
          "article", "The article behind the poisoned-email lab. Read it before you connect an agent to your inbox.",
          ["prompt_injection", "guardrails", "ai_code_security", "mcp"]),
    Video("injection_video", "Generative AI's greatest flaw", "Computerphile", _YT + "rAEqP9VEhe8", "video",
          "Prompt injection explained by a security researcher, with examples.",
          ["prompt_injection", "guardrails", "ai_code_security"]),
    Video("worktree_video", "Git worktrees explained simply", "Codevolution", _YT + "dtCgEwRpJl8", "video",
          "The git feature that gives each agent its own desk.", ["worktrees", "parallel_agents", "version_control"]),
    Video("learn_git", "Learn Git Branching", "learngitbranching.js.org", "https://learngitbranching.js.org/", "interactive",
          "Type real git commands and watch the branches move. The best hour you can spend on git.",
          ["version_control", "merge", "worktrees"]),
    Video("mit_git", "Version control and git (Missing Semester 2026)", "MIT", _MS + "version-control/", "video",
          "Why git works the way it does. After this, the strange commands make sense.", ["version_control", "merge", "code_review"]),
    # ------------------------------------------------------------ shell
    Video("mit_shell", "Introduction to the shell (Missing Semester 2026)", "MIT", _MS + "course-shell/", "video",
          "The lecture that makes a terminal feel like home. The exercises are worth doing.",
          [], ["pwd", "ls", "cd", "paths", "cat", "man", "pipe", "redirect", "chmod", "grep", "find", "script"]),
    Video("mit_cli", "Command-line environment (Missing Semester 2026)", "MIT", _MS + "command-line-environment/", "video",
          "Streams, variables, exit codes and aliases, in a real setup.",
          [], ["variables", "exit_status", "stderr", "alias", "redirect_append", "quoting"]),
    Video("kernighan", "Unix pipeline", "Brian Kernighan on Computerphile", _YT + "bKzonnwoR2I", "video",
          "One of the people behind Unix explains the pipe.", [], ["pipe", "sort", "uniq", "wc"]),
    Video("att_unix", "UNIX: Making computers easier to use (1982)", "AT&T Archives", _YT + "XvDZLjaCJuw", "video",
          "Filmed at Bell Labs over 40 years ago. The commands on their screens still work in yours: that's a principle that lasts.",
          [], ["pipe", "echo", "ls", "cat"]),
    Video("explainshell", "explainshell", "explainshell.com", "https://explainshell.com/", "interactive",
          "Paste any command, for example one an agent wants to run, and see what each part does.",
          [], ["man", "ls_flags", "find", "xargs", "sed", "grep"]),
]}


def labs_for(key: str) -> list[Lab]:
    """Labs for a notebook key (a term id, or 'sh_' + shell lesson id)."""
    if key.startswith("sh_"):
        return [lab for lab in LABS.values() if key[3:] in lab.lessons]
    return [lab for lab in LABS.values() if key in lab.terms]


def videos_for(key: str) -> list[Video]:
    if key.startswith("sh_"):
        return [v for v in VIDEOS.values() if key[3:] in v.lessons]
    return [v for v in VIDEOS.values() if key in v.terms]


def media_text(key: str) -> str:
    """The 'WATCH & PLAY' block of a notebook entry ('' if there is nothing)."""
    lines = [f"  - {lab.icon} play: lab {lab.id}  ({lab.title})" for lab in labs_for(key)[:2]]
    for v in videos_for(key)[:3]:
        lang = " [in Italian]" if v.lang == "it" else ""
        lines.append(f"  - {v.kind}: {v.title} - {v.who}{lang}\n    {v.url}")
    return "WATCH & PLAY\n" + "\n".join(lines) + "\n\n" if lines else ""


def find_videos(query: str) -> list[Video]:
    """Search by term or lesson id first, then by any word in the title or description."""
    q = query.lower().strip()
    exact = [v for v in VIDEOS.values() if q.replace(" ", "_") in v.terms + v.lessons]
    return exact or [v for v in VIDEOS.values() if q in f"{v.title} {v.who} {v.why} {v.kind}".lower()]
