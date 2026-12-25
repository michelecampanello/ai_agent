import argparse
import json
import os
import sys

from dotenv import load_dotenv
from openai import OpenAI, OpenAIError

from call_function import available_functions, build_tools, call_function
from prompts import direct_prompt, system_prompt


def run_agent(
    client, prompt, tools=None, *, preview=False, model="openrouter/free", verbose=False, max_steps=20
):
    instructions = direct_prompt if preview else system_prompt
    messages = [
        {"role": "system", "content": instructions},
        {"role": "user", "content": prompt},
    ]
    for step in range(1, max_steps + 1):
        response = client.chat.completions.create(
            model=model,
            tool_choice="required" if preview else "auto",
            messages=messages.copy(),
            tools=available_functions if tools is None else [schema for _, schema in tools.values()],
        )
        if not response.choices:
            raise RuntimeError("Il modello non ha restituito risposte.")
        choice = response.choices[0]
        if choice.finish_reason == "length":
            raise RuntimeError("Risposta interrotta per limite di token.")
        message = choice.message
        messages.append(message)
        if verbose and response.usage:
            print(f"Passaggio {step}, token {response.usage.total_tokens}", file=sys.stderr)
        if not message.tool_calls:
            if preview and not message.refusal:
                if step == 1 and step < max_steps:
                    continue
                raise RuntimeError("Il modello non ha proposto una chiamata a uno strumento.")
            answer = message.content or message.refusal
            if not answer or not answer.strip():
                raise RuntimeError("Risposta vuota dal modello.")
            return answer

        if preview:
            try:
                return "\n".join(
                    f"{call.function.name}({json.loads(call.function.arguments)})"
                    for call in message.tool_calls
                )
            except (ValueError, TypeError) as error:
                raise RuntimeError("Argomenti JSON non validi.") from error

        if step == max_steps:
            break
        for call in message.tool_calls:
            if call.type != "function":
                raise RuntimeError("Tipo di strumento non supportato.")
            if tools is not None and call.function.name not in tools:
                result_message = {
                    "role": "tool", "tool_call_id": call.id,
                    "content": "Error: unknown or disabled tool",
                }
            else:
                result_message = call_function(call, verbose=verbose)
            if not result_message.get("content"):
                raise RuntimeError(f"Risultato vuoto da {call.function.name}")
            if verbose:
                print(f"-> {result_message['content']}")
            messages.append(result_message)
    raise RuntimeError(f"Raggiunto il limite di {max_steps} richieste al modello senza una risposta finale.")


def main():
    parser = argparse.ArgumentParser(description="Assistente per il progetto calculator")
    parser.add_argument("user_prompt")
    parser.add_argument("--model", default="openrouter/free")
    parser.add_argument("--verbose", action="store_true", help="Mostra argomenti, risultati e token")
    parser.add_argument("--preview", action="store_true", help="Mostra le chiamate senza eseguirle")
    parser.add_argument("--execute", action="store_true", help="Esegui gli strumenti in sola lettura")
    parser.add_argument("--allow-write", action="store_true", help="Consenti sovrascrittura dei file")
    parser.add_argument("--allow-run", action="store_true", help="Consenti Python senza sandbox, anche con accesso in scrittura")
    args = parser.parse_args()
    load_dotenv()
    key = os.getenv("OPENROUTER_API_KEY")
    if not key:
        parser.error("Configura OPENROUTER_API_KEY nel file .env o nell'ambiente.")
    tools = None
    if not args.preview and (args.execute or args.allow_write or args.allow_run):
        tools = build_tools(args.allow_write, args.allow_run)
    try:
        with OpenAI(base_url="https://openrouter.ai/api/v1", api_key=key,
                    timeout=60, max_retries=1) as client:
            answer = run_agent(client, args.user_prompt, tools, preview=args.preview,
                               model=args.model, verbose=args.verbose)
            if not args.preview:
                print("Final response:")
            print(answer)
    except (OpenAIError, RuntimeError) as error:
        parser.exit(1, f"Errore: {error}\n")


if __name__ == "__main__":
    main()
