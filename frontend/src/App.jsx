import { useEffect, useState } from "react";
import { fetchCatalogue, fetchTemplate } from "./api.js";
import { Catalogue } from "./components/Catalogue.jsx";
import { TemplateView } from "./components/TemplateView.jsx";

export function App() {
  const [catalogue, setCatalogue] = useState(null);
  const [error, setError] = useState("");
  const [opened, setOpened] = useState(null);
  const [template, setTemplate] = useState(null);
  const [templateError, setTemplateError] = useState("");

  useEffect(() => {
    let cancelled = false;
    fetchCatalogue()
      .then((data) => {
        if (!cancelled) setCatalogue(data);
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || "Catalogue indisponible.");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!opened) return undefined;
    let cancelled = false;
    setTemplate(null);
    setTemplateError("");
    fetchTemplate(opened.categoryId, opened.code)
      .then((data) => {
        if (!cancelled) setTemplate(data);
      })
      .catch((err) => {
        if (!cancelled) setTemplateError(err.message || "Modèle indisponible.");
      });
    return () => {
      cancelled = true;
    };
  }, [opened]);

  return (
    <>
      <header className={opened ? "masthead is-compact" : "masthead"}>
        <p className="eyebrow">Assistant de rédaction</p>
        <h1>Catalogue des documents</h1>
        <p className="lede">
          Catégories et sous-catégories, dans l’ordre du catalogue produit.
          Ouvrir un modèle charge le fichier Word sans en changer le texte.
        </p>
      </header>
      {error ? <p className="banner error">{error}</p> : null}
      {!catalogue && !error ? <p className="banner">Chargement du catalogue…</p> : null}
      {catalogue && !opened ? (
        <Catalogue
          catalogue={catalogue}
          onOpen={(category, sub) => setOpened({ categoryId: category.id, code: sub.code })}
        />
      ) : null}
      {opened && !template ? (
        <div className="template">
          <button type="button" className="back" onClick={() => { setOpened(null); setTemplate(null); setTemplateError(""); }}>
            Retour au catalogue
          </button>
          {templateError ? <p className="banner error">{templateError}</p> : <p className="banner">Chargement du modèle…</p>}
        </div>
      ) : null}
      {opened && template ? (
        <TemplateView
          template={template}
          onBack={() => { setOpened(null); setTemplate(null); setTemplateError(""); }}
        />
      ) : null}
    </>
  );
}
