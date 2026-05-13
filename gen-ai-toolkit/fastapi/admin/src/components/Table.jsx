import { useMemo } from 'react';
import './Table.css';


const Table = ({ data, onSelectRow }) => {
  const isEmpty = !data || data.length === 0 || typeof data[0] !== 'object';

  const columns = useMemo(() => {
    return isEmpty ? [] : Object.keys(data[0]);
  }, [data, isEmpty]);

  const handleSelectRow = (row) => {
    onSelectRow(row);
  };

  if (isEmpty) {
    return <div className='table-container'><div>No data</div></div>;
  };

  return (
    <div className='table-container'>
      <table>
        <thead>
          <tr>
            {columns.map((col) => {
              return <th key={col}>{col}</th>;
            })}
          </tr>
        </thead>
        <tbody>
          {data.map((row, rowIndex) => {
            const rowKey = row.name || row.id || rowIndex;
            return (
              <tr
                key={rowKey}
                onClick={() => handleSelectRow(row)}
              >
                {columns.map((col, colIndex) => {
                  const cellContent = row[col];
                  return (
                    <td key={`${rowKey}:${col}`}>
                      {colIndex === 0 ? (
                        <button
                          type='button'
                          className='row-select-button'
                          onClick={(e) => {
                            e.stopPropagation();
                            handleSelectRow(row);
                          }}
                        >
                          {cellContent}
                        </button>
                      ) : (
                        cellContent
                      )}
                    </td>
                  );
                })}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
};

export default Table;
