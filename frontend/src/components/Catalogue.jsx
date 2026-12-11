import { useEffect, useState } from "react";

function pad(order) {
  return String(order).padStart(2, "0");
}

export function Catalogue({ catalogue, onOpen }) {
  const categories = catalogue.categories;
  const [activeId, setActiveId] = useState(categories[0]?.id ?? "");
  const total = categories.reduce((sum, category) => sum + category.sub_categories.length, 0);

  useEffect(() => {
    const sections = categories
      .map((category) => document.getElementById(category.id))
      .filter(Boolean);
    if (sections.length === 0) return undefined;

    const observer = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
        if (visible?.target.id) setActiveId(visible.target.id);
      },
      { rootMargin: "-15% 0px -55% 0px", threshold: [0.15, 0.4] },
    );
    sections.forEach((section) => observer.observe(section));
    return () => observer.disconnect();
  }, [categories]);

  return (
    <div className="shell">
      <aside className="index">
        <p className="index-label">
          {categories.length} catégories · {total} sous-catégories
        </p>
        <ol className="index-list">
          {categories.map((category) => (
            <li key={category.id}>
              <a
                href={`#${category.id}`}
                className={category.id === activeId ? "index-link is-active" : "index-link"}
                onClick={() => setActiveId(category.id)}
              >
                <span className="index-order">{pad(category.order)}</span>
                <span>
                  <span className="index-name">{category.name}</span>
                  <span className="index-count">{category.sub_categories.length}</span>
                </span>
              </a>
            </li>
          ))}
        </ol>
      </aside>

      <main className="catalogue">
        {categories.map((category) => (
          <section id={category.id} key={category.id} className="category">
            <header className="category-head">
              <span className="category-order">{pad(category.order)}</span>
              <div>
                <h2>{category.name}</h2>
                <p>{category.summary}</p>
              </div>
            </header>
            <ol className="sub-list">
              {category.sub_categories.map((sub) => (
                <li key={sub.id} className="sub-row">
                  <span className="sub-order">{sub.order}</span>
                  <span className="sub-code">{sub.code}</span>
                  <span className="sub-body">
                    <span className="sub-name">{sub.name}</span>
                    <span className="sub-file">{sub.template_file}</span>
                  </span>
                  <span className={sub.has_template ? "badge ok" : "badge missing"}>
                    {sub.has_template ? "Modèle Word" : "Sans modèle"}
                  </span>
                  {sub.has_template ? (
                    <button type="button" className="open-template" onClick={() => onOpen(category, sub)}>
                      Ouvrir
                    </button>
                  ) : null}
                </li>
              ))}
            </ol>
          </section>
        ))}
      </main>
    </div>
  );
}
