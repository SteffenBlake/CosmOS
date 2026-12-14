using Terminal.Gui;

/// <summary>Selection dropdown operated with Enter, Space and arrow keys.</summary>
public sealed class CosmoComboBox : ComboBox
{
    public bool IsListOpen => IsShow;

    public CosmoComboBox()
    {
        ReadOnly = true;
        AddKeyBinding(Key.Space, Command.Accept);
    }

    public override bool ProcessKey(KeyEvent keyEvent)
    {
        var opensList = keyEvent.Key is Key.Enter or Key.Space;
        if (Enabled && HasFocus && !IsShow && opensList)
        {
            return Expand();
        }
        var movesBetweenInputs = keyEvent.Key is Key.CursorUp or Key.CursorDown;
        if (Enabled && HasFocus && !IsShow && movesBetweenInputs)
        {
            return false;
        }
        return base.ProcessKey(keyEvent);
    }
}
