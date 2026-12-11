using System.Globalization;
using Terminal.Gui;

public sealed class SetupWindow : Window
{
    private readonly TextField fontSizeInput;
    private readonly RadioGroup themeInput;
    private readonly ComboBox keyboardLayoutInput;
    private readonly IReadOnlyList<KeyboardLayout> keyboardLayouts;
    private readonly TextField hostnameInput;
    private readonly TextField timezoneInput;
    private readonly TextField passwordInput = CreateTextInput("", 5, secret: true);
    private readonly TextField passwordConfirmationInput = CreateTextInput("", 7, secret: true);
    private readonly CheckBox autoLoginInput;
    private readonly CheckBox discordInput;
    private readonly CheckBox emailInput;
    private readonly CheckBox readerInput;
    private readonly CheckBox budgetingInput;
    private readonly CheckBox calculatorInput;
    private readonly TabView tabs;
    private readonly TabView.Tab[] pages;
    private readonly Action<Preferences, string> submit;

    public SetupWindow(Preferences preferences, string section, Action<Preferences, string> submit)
        : base("CosmOS — first steps")
    {
        this.submit = submit;
        ConfigureWindow();
        ColorScheme = CreatePalette();
        ApplyApplicationPalette(ColorScheme);
        (fontSizeInput, themeInput) = CreateDisplayInputs(preferences);
        (keyboardLayouts, keyboardLayoutInput) = CreateKeyboardLayoutInput(preferences);
        hostnameInput = CreateTextInput(preferences.Hostname, 1);
        timezoneInput = CreateTextInput(preferences.Timezone, 3);
        autoLoginInput = new CheckBox("Automatic login", preferences.AutoLogin)
        {
            X = 1,
            Y = 9
        };
        discordInput = CreateApplicationToggle("Discord (Discordo)", preferences.EnableDiscord, 4);
        emailInput = CreateApplicationToggle("Email (aerc)", preferences.EnableEmail, 5);
        readerInput = CreateApplicationToggle("Reader", preferences.EnableReader, 6);
        budgetingInput = CreateApplicationToggle("Budgeting (hledger-textual)", preferences.EnableBudgeting, 7);
        calculatorInput = CreateApplicationToggle("Calculator (Numbat)", preferences.EnableCalculator, 8);
        (tabs, pages) = CreateTabs(section);
        Add(tabs);
        ConfigureNavigation();
    }

    private void ConfigureWindow()
    {
        X = 0;
        Y = 0;
        Width = Dim.Fill();
        Height = Dim.Fill();
    }

    private static (TextField FontSize, RadioGroup Theme) CreateDisplayInputs(Preferences preferences)
    {
        var fontSizeInput = CreateTextInput(preferences.FontSize.ToString(CultureInfo.InvariantCulture), 1);
        fontSizeInput.Width = 8;
        var themeInput = new RadioGroup(new NStack.ustring[] { "Dark", "Light" })
        {
            X = 22,
            Y = 3,
            SelectedItem = preferences.Theme == "light" ? 1 : 0
        };
        return (fontSizeInput, themeInput);
    }

    private static (IReadOnlyList<KeyboardLayout> Layouts, ComboBox Input) CreateKeyboardLayoutInput(
        Preferences preferences
    )
    {
        var keyboardLayouts = KeyboardLayouts.ReadInstalledAndCurrentLayouts();
        var keyboardLayoutInput = new ComboBox
        {
            X = 22,
            Y = 11,
            Width = 52,
            Height = 7
        };
        keyboardLayoutInput.SetSource(keyboardLayouts.Select(layout => layout.Label).ToList());
        keyboardLayoutInput.SelectedItem = keyboardLayouts.ToList().FindIndex(
            layout => layout.Layout == preferences.KeyboardLayout && layout.Variant == preferences.KeyboardVariant
        );
        return (keyboardLayouts, keyboardLayoutInput);
    }

    private (TabView Tabs, TabView.Tab[] Pages) CreateTabs(string section)
    {
        var pages = new[]
        {
            new TabView.Tab("Welcome", CreateWelcomeView()),
            new TabView.Tab("Display", CreateDisplayView()),
            new TabView.Tab("System", CreateSystemView()),
            new TabView.Tab("Applications", CreateApplicationsView())
        };
        var tabs = new TabView
        {
            X = 0,
            Y = 0,
            Width = Dim.Fill(),
            Height = Dim.Fill(3)
        };
        foreach (var page in pages)
        {
            tabs.AddTab(page, false);
        }
        var selectedTabIndex = section switch
        {
            "display" => 1,
            "system" => 2,
            "applications" => 3,
            _ => 0
        };
        tabs.SelectedTab = pages[selectedTabIndex];
        return (tabs, pages);
    }

    private static ColorScheme CreatePalette()
    {
        var palette = new ColorScheme
        {
            Normal = Application.Driver.MakeAttribute(Color.Gray, Color.Black),
            Focus = Application.Driver.MakeAttribute(Color.White, Color.DarkGray),
            HotNormal = Application.Driver.MakeAttribute(Color.BrightCyan, Color.Black),
            HotFocus = Application.Driver.MakeAttribute(Color.BrightCyan, Color.DarkGray),
            Disabled = Application.Driver.MakeAttribute(Color.DarkGray, Color.Black)
        };
        return palette;
    }

    private static void ApplyApplicationPalette(ColorScheme palette)
    {
        Colors.Base = palette;
        Colors.Dialog = palette;
        Application.Top.ColorScheme = palette;
    }

    private static TextField CreateTextInput(string value, int row, bool secret = false)
    {
        return new TextField(value)
        {
            X = 22,
            Y = row,
            Width = 28,
            Secret = secret
        };
    }

    private static CheckBox CreateApplicationToggle(string label, bool enabled, int row)
    {
        return new CheckBox(label, enabled)
        {
            X = 1,
            Y = row
        };
    }

    private static Label CreateLabel(string text, int row)
    {
        return new Label(text)
        {
            X = 1,
            Y = row
        };
    }

    private static View CreateWelcomeView()
    {
        var view = new View();
        view.Add(
            CreateLabel(
                "Welcome to CosmOS\n\nSet your display, system and application preferences.\n\n"
                + "Finish saves your settings.",
                1
            )
        );
        return view;
    }

    private View CreateDisplayView()
    {
        var view = new View();
        view.Add(CreateLabel("Font size (8–24):", 1), fontSizeInput);
        view.Add(CreateLabel("Colour scheme:", 3), themeInput);
        return view;
    }

    private View CreateSystemView()
    {
        var view = new View();
        view.Add(CreateLabel("Hostname:", 1), hostnameInput);
        view.Add(CreateLabel("Timezone:", 3), timezoneInput);
        view.Add(CreateLabel("Password (optional):", 5), passwordInput);
        view.Add(CreateLabel("Confirm password:", 7), passwordConfirmationInput);
        view.Add(autoLoginInput);
        view.Add(CreateLabel("Keyboard layout:", 11), keyboardLayoutInput);
        view.Add(CreateLabel("Graphical keyboard changes take effect next session.", 19));
        return view;
    }

    private View CreateApplicationsView()
    {
        var view = new View();
        view.Add(
            CreateLabel(
                "Enabled applications appear under Space → Applications.\n"
                + "Disabling keeps installed software and personal data.",
                1
            )
        );
        view.Add(discordInput, emailInput, readerInput, budgetingInput, calculatorInput);
        return view;
    }

    private static Button CreateButton(string label, int column)
    {
        return new Button(label)
        {
            X = column,
            Y = Pos.AnchorEnd(2)
        };
    }

    private void ConfigureNavigation()
    {
        var back = CreateButton("_Back", 1);
        var next = CreateButton("_Next", 14);
        var finish = CreateButton("_Finish", 27);
        var exit = CreateButton("_Exit", 42);
        back.Clicked += () => MoveTab(-1);
        next.Clicked += () => MoveTab(1);
        finish.Clicked += Finish;
        exit.Clicked += () => Application.RequestStop();
        KeyPress += key =>
        {
            if (MostFocused is TextField || keyboardLayoutInput.HasFocus)
            {
                return;
            }
            Button? button = key.KeyEvent.Key switch
            {
                (Key)'b' or (Key)'B' => back,
                (Key)'n' or (Key)'N' => next,
                (Key)'f' or (Key)'F' => finish,
                (Key)'e' or (Key)'E' => exit,
                _ => null
            };
            if (button is null)
            {
                return;
            }
            key.Handled = true;
            button.OnClicked();
        };
        Add(back, next, finish, exit);
    }

    private void MoveTab(int direction)
    {
        var index = Array.IndexOf(pages, tabs.SelectedTab);
        tabs.SelectedTab = pages[Math.Clamp(index + direction, 0, pages.Length - 1)];
    }

    private Preferences ReadFormPreferences()
    {
        if (!double.TryParse(fontSizeInput.Text.ToString(), CultureInfo.InvariantCulture, out var fontSize))
        {
            throw new Exception("Enter a numeric font size.");
        }
        if (keyboardLayoutInput.SelectedItem < 0)
        {
            throw new Exception("Choose a keyboard layout from the list.");
        }
        var keyboard = keyboardLayouts[keyboardLayoutInput.SelectedItem];
        return new Preferences
        {
            KeyboardLayout = keyboard.Layout,
            KeyboardVariant = keyboard.Variant,
            AutoLogin = autoLoginInput.Checked,
            FontSize = fontSize,
            Theme = themeInput.SelectedItem == 1 ? "light" : "dark",
            Hostname = hostnameInput.Text.ToString() ?? "",
            Timezone = timezoneInput.Text.ToString() ?? "",
            EnableDiscord = discordInput.Checked,
            EnableEmail = emailInput.Checked,
            EnableReader = readerInput.Checked,
            EnableBudgeting = budgetingInput.Checked,
            EnableCalculator = calculatorInput.Checked
        };
    }

    private string ReadConfirmedPassword()
    {
        var password = passwordInput.Text.ToString() ?? "";
        if (password != passwordConfirmationInput.Text.ToString())
        {
            throw new Exception("Passwords do not match.");
        }
        if (password.Length > 0 && password.Length < 8)
        {
            throw new Exception("Set a password of at least 8 characters.");
        }
        if (password.Contains('\n') || password.Contains('\r'))
        {
            throw new Exception("Password must be a single line.");
        }
        return password;
    }

    private void Finish()
    {
        try
        {
            var preferences = ReadFormPreferences();
            var password = ReadConfirmedPassword();
            try
            {
                submit(preferences, password);
            }
            finally
            {
                ClearPasswordInputs();
            }
            Application.RequestStop();
        }
        catch (Exception error)
        {
            MessageBox.ErrorQuery("Setup", error.Message, "OK");
        }
    }

    private void ClearPasswordInputs()
    {
        passwordInput.Text = "";
        passwordConfirmationInput.Text = "";
    }
}
