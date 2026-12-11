import { useState } from "react";
import { generateDocument, submitIntake } from "../api.js";
import { ProseAssist } from "./ProseAssist.jsx";

export function IntakeForm({ template }) {
  const fields = template.required_fields;
  const [values, setValues] = useState(() =>
    Object.fromEntries(fields.map((field) => [field.name, ""])),
  );
  const [missing, setMissing] = useState([]);
  const [message, setMessage] = useState("");
  const [status, setStatus] = useState("");
  const [pending, setPending] = useState("");
  const [generation, setGeneration] = useState(null);

  function updateValue(name, next) {
    setValues((current) => ({ ...current, [name]: next }));
    setMissing((current) => current.filter((item) => item !== name));
    setStatus("");
    setMessage("");
    setGeneration(null);
  }

  async function onSubmit(event) {
    event.preventDefault();
    setPending("validate");
    setMessage("");
    setStatus("");
    setGeneration(null);
    try {
      const result = await submitIntake(template.category_id, template.code, values);
      setMissing([]);
      setStatus("ok");
      setMessage(result.message);
    } catch (error) {
      setStatus("error");
      setMissing(error.missing || []);
      setMessage(error.message || "La saisie n'a pas pu être vérifiée.");
    } finally {
      setPending("");
    }
  }

  async function onGenerate() {
    setPending("generate");
    setMessage("");
    setStatus("");
    setGeneration(null);
    try {
      const result = await generateDocument(template.category_id, template.code, values);
      setMissing([]);
      setStatus("ok");
      setMessage(result.message);
      setGeneration(result.document_generated ? result : null);
    } catch (error) {
      setStatus("error");
      setMissing(error.missing || []);
      setMessage(error.message || "Le document n'a pas pu être généré.");
    } finally {
      setPending("");
    }
  }

  return (
    <>
    <form className="intake" onSubmit={onSubmit}>
      <p className="step-kicker">Étape 1</p>
      <h3>Champs obligatoires</h3>
      <p className="intake-note">
        Ces champs viennent du modèle. Tant que l’un d’eux est vide, aucun fichier n’est écrit.
      </p>
      {fields.length === 0 ? (
        <p>Ce modèle n’a aucun champ à saisir.</p>
      ) : (
        <div className="intake-fields">
          {fields.map((field) => {
            const invalid = missing.includes(field.name);
            return (
              <label key={field.name} className={invalid ? "intake-row is-missing" : "intake-row"}>
                <span>
                  <span className="intake-name">{field.name}</span>
                  <span className="intake-meta">
                    {field.tokens.join(" · ")}
                    {field.occurrences > 1 ? ` · ${field.occurrences} fois` : ""}
                  </span>
                </span>
                <input
                  name={field.name}
                  type={field.input_type}
                  value={values[field.name] ?? ""}
                  aria-invalid={invalid}
                  onChange={(event) => updateValue(field.name, event.target.value)}
                />
              </label>
            );
          })}
        </div>
      )}
      <div className="intake-actions">
        <button type="submit" className="open-template" disabled={pending !== ""}>
          {pending === "validate" ? "Vérification…" : "Valider la saisie"}
        </button>
        <button type="button" className="primary" disabled={pending !== ""} onClick={onGenerate}>
          {pending === "generate" ? "Génération…" : "Générer le Word"}
        </button>
      </div>
      {message ? <p className={status === "ok" ? "intake-message ok" : "intake-message error"}>{message}</p> : null}
      <div className="exports">
        <p className="step-kicker">Étape 2</p>
        <h3>Document Word</h3>
        {generation?.document_generated ? (
          <div className="export-links">
            <a className="primary" href={generation.docx_url} download={generation.filename}>
              Télécharger le Word
            </a>
            <a className="open-template" href={generation.pdf_url}>
              Exporter en PDF
            </a>
          </div>
        ) : (
          <p className="intake-note">Le PDF est proposé seulement après un Word réussi.</p>
        )}
      </div>
    </form>
    <ProseAssist generationId={generation?.document_generated ? generation.id : null} />
    </>
  );
}

