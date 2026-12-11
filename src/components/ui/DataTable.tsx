import { useMemo, useState } from 'react';
import { ChevronLeft, ChevronRight } from 'lucide-react';

function TableSkeleton({ columns, rows = 5 }: any) {
  return (
    <>
      {Array.from({ length: rows }).map((_, rowIndex) => (
        <tr key={`sk-${rowIndex}`} className="animate-pulse">
          {columns.map((col) => (
            <td key={col.key} className="py-3">
              <div className="mx-1 h-4 rounded bg-cg-border dark:bg-slate-700/60" />
            </td>
          ))}
        </tr>
      ))}
    </>
  );
}

/**
 * Tabla densa estilo Cloud Gestion con encabezado celeste, filas zebra y paginación.
 */
export default function DataTable({
  columns,
  rows,
  loading = false,
  skeletonRows = 6,
  rowKey = (row: any, i: any) => row.id ?? i,
  emptyMessage = 'No hay registros',
  initialPageSize = 20,
  pageSizeOptions = [10, 20, 50, 100],
}: any) {
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(initialPageSize);

  const total = rows.length;
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const currentPage = Math.min(page, totalPages);

  const pageRows = useMemo(() => {
    const start = (currentPage - 1) * pageSize;
    return rows.slice(start, start + pageSize);
  }, [rows, currentPage, pageSize]);

  const from = loading || total === 0 ? 0 : (currentPage - 1) * pageSize + 1;
  const to = loading ? 0 : Math.min(currentPage * pageSize, total);

  const alignClass = (align: any) =>
    align === 'right' ? 'text-right' : align === 'center' ? 'text-center' : 'text-left';

  return (
    <div className="cg-table-wrap">
      <div className="overflow-x-auto">
        <table className="cg-table">
          <thead>
            <tr>
              {columns.map((col) => (
                <th key={col.key} className={`${alignClass(col.align)} ${col.className || ''}`}>
                  {col.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <TableSkeleton columns={columns} rows={skeletonRows} />
            ) : (
              <>
                {pageRows.map((row, index) => (
                  <tr key={rowKey(row, index)}>
                    {columns.map((col) => (
                      <td key={col.key} className={`${alignClass(col.align)} ${col.className || ''}`}>
                        {col.render ? col.render(row, index) : row[col.key]}
                      </td>
                    ))}
                  </tr>
                ))}
                {total === 0 && (
                  <tr>
                    <td colSpan={columns.length} className="py-10 text-center text-cg-muted">
                      {emptyMessage}
                    </td>
                  </tr>
                )}
              </>
            )}
          </tbody>
        </table>
      </div>

      <div className="cg-pagination">
        <div className="flex items-center gap-2">
          <span>Mostrar</span>
          <select
            value={pageSize}
            onChange={(e) => {
              setPageSize(Number(e.target.value));
              setPage(1);
            }}
            className="rounded-md border border-cg-panelBorder bg-cg-surface px-2 py-1 text-sm text-cg-ink focus:border-cg-primary focus:outline-none dark:border-cg-border dark:bg-cg-surface dark:text-cg-ink"
            disabled={loading}
          >
            {pageSizeOptions.map((opt) => (
              <option key={opt} value={opt}>
                {opt}
              </option>
            ))}
          </select>
          <span>por página</span>
        </div>

        <div className="flex items-center gap-3">
          <span>
            {loading ? 'Cargando…' : `${from}-${to} de ${total}`}
          </span>
          <div className="flex items-center gap-1">
            <button
              type="button"
              className="cg-page-btn"
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              disabled={loading || currentPage <= 1}
              aria-label="Página anterior"
            >
              <ChevronLeft size={14} />
            </button>
            <span className="cg-page-btn cg-page-btn-active">{currentPage}</span>
            <button
              type="button"
              className="cg-page-btn"
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              disabled={loading || currentPage >= totalPages}
              aria-label="Página siguiente"
            >
              <ChevronRight size={14} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
