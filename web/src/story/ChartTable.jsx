/** The same figures as the chart beside it, for screen readers. */
export default function ChartTable({ caption, columns, rows }) {
  return (
    <div className="hidden-text">
      <table>
        <caption>{caption}</caption>
        <thead><tr>{columns.map((c) => <th key={c} scope="col">{c}</th>)}</tr></thead>
        <tbody>
          {rows.map(([name, ...cells]) => (
            <tr key={name}><th scope="row">{name}</th>{cells.map((cell, i) => <td key={columns[i + 1]}>{cell}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
