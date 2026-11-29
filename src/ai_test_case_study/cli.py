import argparse
from pathlib import Path

from . import bug, evaluate, export, generate, llm, wiki
from .story import load_story


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="ai-test-case-study", description="Drafts test cases from a user story, grounded in a product wiki.")
    commands = parser.add_subparsers(dest="command", required=True)

    ingest = commands.add_parser("ingest", help="Index the product wiki into the local vector database.")
    ingest.add_argument("--wiki", default="wiki", help="folder with the wiki .md pages (default: wiki)")
    ingest.add_argument("--db", default=wiki.DEFAULT_DB, help=f"Qdrant folder (default: {wiki.DEFAULT_DB})")

    gen = commands.add_parser("generate", help="Draft test cases for a user story (.md).")
    gen.add_argument("story", help="path to the story file")
    gen.add_argument("--db", default=wiki.DEFAULT_DB, help=f"Qdrant folder (default: {wiki.DEFAULT_DB})")
    gen.add_argument(
        "--model",
        default="mock",
        help="mock (default, no API key) or provider/name: anthropic/claude-opus-5-5, openai/<model>, gemini/<model>",
    )
    gen.add_argument("--lang", default="en", choices=sorted(generate.LANGUAGES), help="test case language")
    gen.add_argument("--format", default="json", choices=list(export.FORMATS), help="output format (default: json)")
    gen.add_argument("--prompt", default="v2", help="bundled prompt name (no-wiki, v1, v2) or a file path (default: v2)")
    gen.add_argument("--out", help="file to write; prints to the screen when omitted")

    bg = commands.add_parser("bug", help="Turn a QA's free-text bug note (.md) into a structured bug report.")
    bg.add_argument("note", help="path to the bug note; its first line is 'Story: KEY-1'")
    bg.add_argument("--stories", default="evals/stories", help="folder with the <KEY>.md stories (default: evals/stories)")
    bg.add_argument("--model", default="mock", help="mock (default, no API key) or provider/name, as in generate")
    bg.add_argument("--lang", default="en", choices=sorted(generate.LANGUAGES), help="bug report language")
    bg.add_argument("--format", default="md", choices=list(export.BUG_FORMATS), help="output format (default: md)")
    bg.add_argument("--prompt", default="bug-v1", help="bundled prompt name (bug-note-only, bug-v1) or a file path (default: bug-v1)")
    bg.add_argument("--out", help="file to write, for the QA to review and edit; prints to the screen when omitted")

    ev = commands.add_parser("evaluate", help="Score prompts and models on the eval stories; writes a Markdown report.")
    ev.add_argument("--stories", default="evals/stories", help="folder with <KEY>.md + <KEY>.gold.json")
    ev.add_argument("--prompt", nargs="+", default=["v2"], help="one or more prompts (default: v2)")
    ev.add_argument("--models", nargs="+", default=["mock"], help="one or more models (default: mock)")
    ev.add_argument("--wiki", default="wiki", help="wiki folder, to check cited sources exist (default: wiki)")
    ev.add_argument("--db", default=wiki.DEFAULT_DB, help=f"Qdrant folder (default: {wiki.DEFAULT_DB})")
    ev.add_argument("--out", help="report file; prints to the screen when omitted")

    eb = commands.add_parser("evaluate-bugs", help="Score bug prompts and models on the eval bug notes; writes a Markdown report.")
    eb.add_argument("--bugs", default="evals/bugs", help="folder with <ID>.md bug notes + <ID>.gold.json")
    eb.add_argument("--stories", default="evals/stories", help="folder with the <KEY>.md stories (default: evals/stories)")
    eb.add_argument("--prompt", nargs="+", default=["bug-note-only", "bug-v1"], help="one or more prompts (default: both)")
    eb.add_argument("--models", nargs="+", default=["mock"], help="one or more models (default: mock)")
    eb.add_argument("--out", help="report file; prints to the screen when omitted")

    args = parser.parse_args(argv)
    try:
        run(args)
    except (ValueError, RuntimeError, OSError) as error:  # user-facing problems: show the message, not a traceback
        parser.exit(1, f"error: {error}\n")


def run(args: argparse.Namespace) -> None:
    if args.command == "ingest":
        count = wiki.ingest(args.wiki, args.db, wiki.fastembed_embedder())
        print(f"Indexed {count} chunks from {args.wiki} into {args.db}")
    elif args.command == "generate":
        llm.load_dotenv()
        story = load_story(args.story)
        call = None if args.model == "mock" else llm.make_llm(args.model)  # fails on a missing key before the slow search
        template = generate.resolve_prompt(args.prompt)
        context = {} if template.stem == generate.NO_WIKI else generate.retrieve(story, args.db, wiki.fastembed_embedder())
        cases = generate.generate(story, context, call or generate.mock_llm(story, context), args.lang, template)
        text = export.FORMATS[args.format](story, cases)
        if not args.out:
            print(text, end="")
        else:
            # BOM only for the CSV, so Excel shows accents.
            Path(args.out).write_text(text, encoding="utf-8-sig" if args.format == "csv" else "utf-8", newline="")
            print(f"Wrote {len(cases.test_cases)} test cases to {args.out}")
    elif args.command == "bug":
        llm.load_dotenv()
        note = bug.load_note(args.note)
        story = load_story(Path(args.stories) / f"{note.story_key}.md")
        call = llm.make_llm(args.model) if args.model != "mock" else bug.mock_llm(note, story)
        report = bug.generate(note, story, call, args.lang, generate.resolve_prompt(args.prompt))
        text = export.BUG_FORMATS[args.format](story, report)
        if not args.out:
            print(text, end="")
        else:
            Path(args.out).write_text(text, encoding="utf-8")
            print(f"Wrote bug report to {args.out}; review and edit it before opening the bug")
    elif args.command == "evaluate":
        llm.load_dotenv()
        prompts = [generate.resolve_prompt(p) for p in args.prompt]
        real = {m: llm.make_llm(m) for m in args.models if m != "mock"}  # checks every key before any call
        suite = evaluate.load_suite(args.stories)
        embed = wiki.fastembed_embedder()
        contexts = {story.key: generate.retrieve(story, args.db, embed) for story, _ in suite}
        wiki_ids = {c["id"] for c in wiki.load_chunks(args.wiki)}

        def make(model: str, story, context):
            return real[model] if model in real else generate.mock_llm(story, context)

        rows = evaluate.run(suite, contexts, prompts, args.models, make, wiki_ids)
        _write_report(evaluate.report(rows, suite), args.out, len(rows))
    elif args.command == "evaluate-bugs":
        llm.load_dotenv()
        prompts = [generate.resolve_prompt(p) for p in args.prompt]
        real = {m: llm.make_llm(m) for m in args.models if m != "mock"}  # checks every key before any call
        suite = evaluate.load_bug_suite(args.bugs, args.stories)
        rows = evaluate.run_bugs(suite, prompts, args.models, lambda m, note, story: real.get(m) or bug.mock_llm(note, story))
        _write_report(evaluate.bug_report(rows, suite), args.out, len(rows))


def _write_report(text: str, out: str | None, runs: int) -> None:
    if out:
        Path(out).write_text(text, encoding="utf-8")
        print(f"Wrote report for {runs} runs to {out}")
    else:
        print(text, end="")


if __name__ == "__main__":
    main()
