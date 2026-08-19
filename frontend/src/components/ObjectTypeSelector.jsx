import { useState, useMemo } from "react";
import { useApp } from "../context/AppContext";

export default function ObjectTypeSelector() {
  const { availableClasses, classesLoaded, selectedClasses, toggleClass, selectAllClasses, deselectAllClasses } = useApp();
  const [filter, setFilter] = useState("");

  const visibleClasses = useMemo(() => {
    if (!filter.trim()) return availableClasses;
    const q = filter.trim().toLowerCase();
    return availableClasses.filter((c) => c.toLowerCase().includes(q));
  }, [availableClasses, filter]);

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-gray-300">
          Object Types {classesLoaded && <span className="text-gray-500">({selectedClasses.length}/{availableClasses.length})</span>}
        </h3>
        <div className="space-x-2 text-xs">
          <button onClick={selectAllClasses} className="text-blue-400 hover:text-blue-300">
            Select All
          </button>
          <button onClick={deselectAllClasses} className="text-blue-400 hover:text-blue-300">
            Deselect All
          </button>
        </div>
      </div>

      {!classesLoaded && (
        <div className="text-xs text-gray-500 italic">
          Loading recognizable classes from the model...
        </div>
      )}

      {classesLoaded && (
        <>
          <input
            type="text"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
            placeholder={`Filter ${availableClasses.length} classes...`}
            className="w-full bg-gray-800 text-gray-200 text-sm rounded px-2 py-1 border border-gray-700 focus:outline-none focus:border-blue-500"
          />
          <div className="grid grid-cols-2 gap-1.5 max-h-64 overflow-y-auto pr-1">
            {visibleClasses.map((cls) => (
              <label
                key={cls}
                className="flex items-center gap-2 text-sm text-gray-200 bg-gray-800 rounded px-2 py-1.5 cursor-pointer hover:bg-gray-700"
              >
                <input
                  type="checkbox"
                  checked={selectedClasses.includes(cls)}
                  onChange={() => toggleClass(cls)}
                  className="accent-blue-500"
                />
                <span className="capitalize truncate">{cls}</span>
              </label>
            ))}
            {visibleClasses.length === 0 && (
              <div className="col-span-2 text-xs text-gray-500 italic py-2">No classes match "{filter}"</div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
