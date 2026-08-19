import { useApp, ALL_CLASSES } from "../context/AppContext";

export default function ObjectTypeSelector() {
  const { selectedClasses, toggleClass, selectAllClasses, deselectAllClasses } = useApp();

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-gray-300">Object Types</h3>
        <div className="space-x-2 text-xs">
          <button onClick={selectAllClasses} className="text-blue-400 hover:text-blue-300">
            Select All
          </button>
          <button onClick={deselectAllClasses} className="text-blue-400 hover:text-blue-300">
            Deselect All
          </button>
        </div>
      </div>
      <div className="grid grid-cols-2 gap-1.5">
        {ALL_CLASSES.map((cls) => (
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
            <span className="capitalize">{cls}</span>
          </label>
        ))}
      </div>
    </div>
  );
}
