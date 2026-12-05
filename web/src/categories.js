export const CATEGORIES = {
  light: { label: "Свет", color: "#f1c40f", emoji: "💡" },
  water: { label: "Вода", color: "#3498db", emoji: "💧" },
  gas: { label: "Газ", color: "#e67e22", emoji: "🔥" },
  heating: { label: "Отопление", color: "#e74c3c", emoji: "🌡" },
  other: { label: "Другое", color: "#9b59b6", emoji: "❓" },
};

export const CATEGORY_OPTIONS = [
  { value: "all", label: "Все категории" },
  ...Object.entries(CATEGORIES).map(([value, { label, emoji }]) => ({
    value,
    label: `${emoji} ${label}`,
  })),
];
