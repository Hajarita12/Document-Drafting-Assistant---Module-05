import { IntakeForm } from "./IntakeForm.jsx";

function Segments({ segments }) {
  return segments.map((segment, index) =>
    segment.kind === "placeholder" ? (
      <mark key={index} className="slot" title={segment.name}>
        {segment.text}
      </mark>
    ) : (
      <span key={index}>{segment.text}</span>
    ),
  );
}

function Blocks({ blocks }) {
  return blocks.map((block, index) => {
    if (block.type === "table") {
      return (
        <table key={index} className="doc-table">
          <tbody>
            {block.rows.map((row, rowIndex) => (
              <tr key={rowIndex}>
                {row.map((cell, cellIndex) => (
                  <td key={cellIndex} colSpan={cell.colspan > 1 ? cell.colspan : undefined}>
                    <Blocks blocks={cell.blocks} />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      );
    }
    return (
      <p key={index} className="doc-p">
        <Segments segments={block.segments} />
      </p>
    );
  });
}

export function TemplateView({ template, onBack }) {
  return (
    <article className="template">
      <button type="button" className="back" onClick={onBack}>
        Retour au catalogue
      </button>
      <header className="template-head">
        <p className="eyebrow">
          {template.category_name} · {template.code}
        </p>
        <h2>{template.name}</h2>
        <p className="template-file">{template.template_file}</p>
        <p className="lede">
          Modèle chargé depuis templates/. Le fichier n’est pas modifié : la structure,
          les phrases figées et les espaces réservés sont ceux du document Word.
        </p>
      </header>

      <div className="workspace">
        <div className="work">
          <IntakeForm key={template.template_file} template={template} />
        </div>
        <div className="preview">
      <section className="slot-index">
        <h3>
          {template.placeholders.length === 0
            ? "Aucun espace réservé dans ce modèle"
            : `${template.placeholders.length} espaces réservés`}
        </h3>
        {template.placeholders.length > 0 ? (
          <ul>
            {template.placeholders.map((item) => (
              <li key={`${item.name}-${item.token}`}>
                <mark className="slot">{item.token}</mark>
                <span>
                  {item.name}
                  {item.occurrences > 1 ? ` · ${item.occurrences}` : ""}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p>Tout le texte chargé est une phrase figée.</p>
        )}
      </section>

      {template.regions.map((region) => (
        <section key={`${region.role}-${region.label}`} className="region">
          <h3>{region.label}</h3>
          <div className="sheet">
            <Blocks blocks={region.blocks} />
          </div>
        </section>
      ))}
        </div>
      </div>
    </article>
  );
}
