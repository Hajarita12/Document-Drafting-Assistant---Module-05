import { useEffect, useState } from "react";
import { draftProse } from "../api.js";

const TASKS = [
  {
    id: "minutes",
    label: "Compte rendu",
    hint: "Des notes brutes deviennent un passage de compte rendu.",
    placeholder: "Présents, décisions, prochaine séance…",
  },
  {
    id: "translation",
    label: "Traduction",
    hint: "Le texte est traduit. Le modèle Word n’est pas reconstruit.",
    placeholder: "Collez le passage à traduire.",
  },
  {
    id: "marketing",
    label: "Marketing",
    hint: "Quelques éléments deviennent un court paragraphe.",
    placeholder: "Public, offre, ton souhaité.",
  },
];

export function ProseAssist({ generationId }) {
  const ready = Boolean(generationId);
  const [task, setTask] = useState("minutes");
  const [targetLanguage, setTargetLanguage] = useState("en");
  const [source, setSource] = useState("");
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState("");
  const [status, setStatus] = useState("");
  const [passage, setPassage] = useState(null);
  const current = TASKS.find((item) => item.id === task) ?? TASKS[0];

  useEffect(() => {
    setPending(false);
    setMessage("");
    setStatus("");
    setPassage(null);
  }, [generationId]);

  async function onDraft() {
    setPending(true);
    setMessage("");
    setStatus("");
    setPassage(null);
    try {
      const result = await draftProse(generationId, task, source, targetLanguage);
      setStatus("ok");
      setMessage(result.message);
      setPassage(result);
    } catch (error) {
      setStatus("error");
      setMessage(error.message || "Le modèle local n'a pas pu rédiger le passage.");
    } finally {
      setPending(false);
    }
  }

  return (
    <section className={ready ? "prose" : "prose is-locked"}>
      <p className="step-kicker">Étape 3</p>
      <h3>Texte libre</h3>
      <p className="intake-note">
        {ready
          ? "Qwen 3.5 4B rédige seulement ce passage, puis l’ajoute au Word déjà créé."
          : "Disponible après un Word réussi. Le passage est alors ajouté au fichier, sans changer sa mise en page."}
      </p>
      <div className="choice-row" role="group" aria-label="Tâche de rédaction">
        {TASKS.map((item) => (
          <button
            key={item.id}
            type="button"
            className={item.id === task ? "choice is-selected" : "choice"}
            aria-pressed={item.id === task}
            disabled={!ready || pending}
            onClick={() => setTask(item.id)}
          >
            {item.label}
          </button>
        ))}
      </div>
      <p className="intake-note">{current.hint}</p>
      {task === "translation" ? (
        <div className="choice-row" role="group" aria-label="Langue cible">
          <button
            type="button"
            className={targetLanguage === "fr" ? "choice is-selected" : "choice"}
            aria-pressed={targetLanguage === "fr"}
            disabled={!ready || pending}
            onClick={() => setTargetLanguage("fr")}
          >
            Français
          </button>
          <button
            type="button"
            className={targetLanguage === "en" ? "choice is-selected" : "choice"}
            aria-pressed={targetLanguage === "en"}
            disabled={!ready || pending}
            onClick={() => setTargetLanguage("en")}
          >
            Anglais
          </button>
        </div>
      ) : null}
      <textarea
        value={source}
        placeholder={current.placeholder}
        onChange={(event) => setSource(event.target.value)}
        disabled={!ready || pending}
      />
      <button type="button" className="primary" disabled={!ready || pending} onClick={onDraft}>
        {pending ? "Rédaction…" : "Rédiger le passage"}
      </button>
      {message ? <p className={status === "ok" ? "intake-message ok" : "intake-message error"}>{message}</p> : null}
      {passage ? (
        <blockquote className="generated-prose">
          <p className="generated-label">{passage.label}</p>
          {passage.passage.split("\n").map((line, index) => (
            <p key={index}>{line}</p>
          ))}
        </blockquote>
      ) : null}
    </section>
  );
}
