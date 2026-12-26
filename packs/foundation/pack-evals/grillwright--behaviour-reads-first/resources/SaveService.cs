using System.IO;
using System.Text.Json;

public sealed class SaveData
{
    public int Version { get; set; } = 3;
    public string Scene { get; set; } = "";
    public int PlayerHealth { get; set; }
}

public sealed class SaveService
{
    // The save menu draws one row per slot.
    public const int MaxSlots = 5;

    private readonly string _folder;

    public SaveService(string folder) => _folder = folder;

    public void Save(int slot, SaveData data)
    {
        if (slot < 0 || slot >= MaxSlots)
            throw new System.ArgumentOutOfRangeException(nameof(slot));
        File.WriteAllText(PathFor(slot), JsonSerializer.Serialize(data));
    }

    public SaveData? Load(int slot) =>
        File.Exists(PathFor(slot))
            ? JsonSerializer.Deserialize<SaveData>(File.ReadAllText(PathFor(slot)))
            : null;

    private string PathFor(int slot) => Path.Combine(_folder, $"slot{slot}.json");
}
