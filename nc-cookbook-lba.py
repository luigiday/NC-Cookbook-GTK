import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Gio, GObject, Adw
import json
import os

CONFIG_PATH = os.path.expanduser("~/.config/LuigidaySofts/NC-Cookbook/config.json")
currentver = "1.0.1"  # Update this with your app version

print("NC Cookbook GTK\nMade with <3 by LuigidaySofts\nBtw ignore all the log error about that \"null\" thing, it's just a GTK bug that will be fixed in the future.\nIf you have any issues, please report them on the GitHub page (see about window)")

def load_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r") as f:
            return json.load(f)
    return {}

def save_config(config):
    config_dir = os.path.dirname(CONFIG_PATH)
    if not os.path.exists(config_dir):
        os.makedirs(config_dir, exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f)

def load_recipes(folder):
    recipes = []
    if not folder or not os.path.isdir(folder):
        return recipes
    for root, dirs, files in os.walk(folder):
        for file in files:
            if file.endswith(".json"):
                try:
                    full_path = os.path.join(root, file)
                    with open(full_path, "r") as f:
                        data = json.load(f)
                        if data.get("@type") == "Recipe":
                            data["_filepath"] = full_path  # Track file path
                            recipes.append(data)
                except Exception as e:
                    print(f"Error loading {file}: {e}")
    return recipes

class RecipeItem(GObject.Object):
    name = GObject.Property(type=str)
    data = GObject.Property(type=object)

    def __init__(self, name, data):
        super().__init__()
        self.name = name
        self.data = data

class RecipeViewer(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Nextcloud Cookbook Viewer")
        self.set_default_size(700, 500)
        self.config = load_config()
        self.folder = self.config.get("folder", "")
        self.recipes = load_recipes(self.folder)
        self.current_recipe = None

        # Main Stack
        self.stack = Gtk.Stack()
        clamp = Adw.Clamp(child=self.stack)

        # HeaderBar with hamburger menu and back button
        self.header_bar = Adw.HeaderBar()
        self.header_bar.set_title_widget(Adw.WindowTitle(title="Nextcloud Cookbook", subtitle=""))

        # Hamburger menu
        self.menu_model = Gio.Menu()
        self.menu_model.append("Change Folder", "app.change_folder")
        self.menu_model.append("About", "app.about")
        self.menu_button = Gtk.MenuButton()
        self.menu_button.set_menu_model(self.menu_model)
        self.header_bar.pack_end(self.menu_button)

        # Back button (icon only)
        self.back_button = Gtk.Button(icon_name="go-previous-symbolic")
        self.back_button.set_tooltip_text("Back")
        self.back_button.connect("clicked", self.on_back)
        self.header_bar.pack_start(self.back_button)
        self.back_button.set_visible(False)  # Only show on details/edit screens

        # ToolbarView for modern layout
        toolbar_view = Adw.ToolbarView()
        toolbar_view.add_top_bar(self.header_bar)
        toolbar_view.set_content(clamp)

        # Recipe List (modern Adwaita style)
        self.recipes_list = Gtk.ListBox()
        self.recipes_list.add_css_class("boxed-list")
        self.recipes_list.set_selection_mode(Gtk.SelectionMode.NONE)
        for recipe in self.recipes:
            row = Adw.ActionRow(title=recipe.get("name", "Unnamed"))
            row.set_activatable(True)
            row.connect("activated", self.on_recipe_activated, recipe)
            self.recipes_list.append(row)

        list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        list_box.set_margin_top(24)
        list_box.set_margin_bottom(24)
        list_box.set_margin_start(24)
        list_box.set_margin_end(24)
        list_box.append(self.recipes_list)

        self.stack.add_titled(list_box, "list", "Recipe List")

        # Details Screen
        self.details_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        self.details_box.set_margin_top(24)
        self.details_box.set_margin_bottom(24)
        self.details_box.set_margin_start(24)
        self.details_box.set_margin_end(24)

        self.details_title = Adw.WindowTitle(title="", subtitle="")
        self.details_box.append(self.details_title)

        self.details_desc_row = Adw.ActionRow(title="Description")
        self.details_desc_label = Gtk.Label()
        self.details_desc_label.set_wrap(True)
        self.details_desc_label.set_max_width_chars(80)
        self.details_desc_row.add_suffix(self.details_desc_label)
        self.details_box.append(self.details_desc_row)

        # Horizontal layout for ingredients and instructions
        details_side_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=24)
        self.details_box.append(details_side_box)

        self.ingredients_group = Adw.PreferencesGroup(title="Ingredients")
        self.ingredients_list = Gtk.ListBox()
        self.ingredients_list.add_css_class("boxed-list")
        self.ingredients_group.add(self.ingredients_list)
        details_side_box.append(self.ingredients_group)

        self.instructions_group = Adw.PreferencesGroup(title="Instructions")
        self.instructions_list = Gtk.ListBox()
        self.instructions_list.add_css_class("boxed-list")
        self.instructions_group.add(self.instructions_list)
        details_side_box.append(self.instructions_group)

        # Edit button
        edit_btn = Gtk.Button(label="Edit")
        edit_btn.connect("clicked", self.on_edit)
        self.details_box.append(edit_btn)

        self.stack.add_titled(self.details_box, "details", "Recipe Details")

        # Edit Screen with horizontal layout
        self.edit_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        self.edit_box.set_margin_top(24)
        self.edit_box.set_margin_bottom(24)
        self.edit_box.set_margin_start(24)
        self.edit_box.set_margin_end(24)

        self.edit_title = Adw.WindowTitle(title="Edit Recipe", subtitle="")
        self.edit_box.append(self.edit_title)

        # Horizontal box for editable ingredients/instructions
        edit_side_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=24)
        self.edit_box.append(edit_side_box)

        # Editable ingredients
        self.edit_ingredients_group = Adw.PreferencesGroup(title="Ingredients")
        self.edit_ingredients_list = Gtk.ListBox()
        self.edit_ingredients_list.add_css_class("boxed-list")
        self.edit_ingredients_group.add(self.edit_ingredients_list)
        edit_side_box.append(self.edit_ingredients_group)

        ing_add_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.add_ingredient_entry = Gtk.Entry()
        self.add_ingredient_entry.set_placeholder_text("Add ingredient")
        self.add_ingredient_btn = Gtk.Button(label="Add")
        self.add_ingredient_btn.connect("clicked", self.on_add_ingredient)
        ing_add_box.append(self.add_ingredient_entry)
        ing_add_box.append(self.add_ingredient_btn)
        self.edit_ingredients_group.add(ing_add_box)

        # Editable instructions
        self.edit_instructions_group = Adw.PreferencesGroup(title="Instructions")
        self.edit_instructions_list = Gtk.ListBox()
        self.edit_instructions_list.add_css_class("boxed-list")
        self.edit_instructions_group.add(self.edit_instructions_list)
        edit_side_box.append(self.edit_instructions_group)

        ins_add_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.add_instruction_entry = Gtk.Entry()
        self.add_instruction_entry.set_placeholder_text("Add instruction")
        self.add_instruction_btn = Gtk.Button(label="Add")
        self.add_instruction_btn.connect("clicked", self.on_add_instruction)
        ins_add_box.append(self.add_instruction_entry)
        ins_add_box.append(self.add_instruction_btn)
        self.edit_instructions_group.add(ins_add_box)

        # Save button
        save_btn = Gtk.Button(label="Save")
        save_btn.connect("clicked", self.on_save_edit)
        self.edit_box.append(save_btn)

        self.stack.add_titled(self.edit_box, "edit", "Edit Recipe")

        # Final layout
        main_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        main_box.append(toolbar_view)
        self.set_content(main_box)
        self.stack.set_visible_child_name("list")

        # Actions for hamburger menu
        app.add_action(Gio.SimpleAction(name="change_folder"))
        app.lookup_action("change_folder").connect("activate", self.on_choose_folder)
        app.add_action(Gio.SimpleAction(name="back"))
        app.lookup_action("back").connect("activate", self.on_back)
        app.add_action(Gio.SimpleAction(name="about"))
        app.lookup_action("about").connect("activate", self.about)

    def on_recipe_activated(self, row, recipe):
        self.current_recipe = recipe
        self.show_recipe(recipe)
        self.update_header_bar(show_back=True)
        self.stack.set_visible_child_name("details")

    def show_recipe(self, recipe):
        self.details_title.set_title(recipe.get("name", ""))
        self.details_desc_label.set_text(recipe.get("description", ""))

        # Ingredients
        child = self.ingredients_list.get_first_child()
        while child:
            next_child = child.get_next_sibling()
            self.ingredients_list.remove(child)
            child = next_child
        for ing in recipe.get("recipeIngredient", []):
            row = Adw.ActionRow(title=ing)
            self.ingredients_list.append(row)

        # Instructions
        child = self.instructions_list.get_first_child()
        while child:
            next_child = child.get_next_sibling()
            self.instructions_list.remove(child)
            child = next_child
        for i, step in enumerate(recipe.get("recipeInstructions", [])):
            row = Adw.ActionRow(title=f"{i+1}. {step}")
            self.instructions_list.append(row)

    def on_edit(self, button):
        self.populate_edit_screen()
        self.update_header_bar(show_back=True)
        self.stack.set_visible_child_name("edit")

    def populate_edit_screen(self):
        recipe = self.current_recipe
        self.edit_title.set_title(f"Edit: {recipe.get('name', '')}")

        # Ingredients
        child = self.edit_ingredients_list.get_first_child()
        while child:
            next_child = child.get_next_sibling()
            self.edit_ingredients_list.remove(child)
            child = next_child
        for ing in recipe.get("recipeIngredient", []):
            row = Adw.ActionRow(title=ing)
            remove_btn = Gtk.Button(icon_name="user-trash-symbolic")
            remove_btn.connect("clicked", self.on_remove_ingredient, ing)
            row.add_suffix(remove_btn)
            self.edit_ingredients_list.append(row)

        # Instructions
        child = self.edit_instructions_list.get_first_child()
        while child:
            next_child = child.get_next_sibling()
            self.edit_instructions_list.remove(child)
            child = next_child
        for i, step in enumerate(recipe.get("recipeInstructions", [])):
            row = Adw.ActionRow(title=f"{i+1}. {step}")
            remove_btn = Gtk.Button(icon_name="user-trash-symbolic")
            remove_btn.connect("clicked", self.on_remove_instruction, step)
            row.add_suffix(remove_btn)
            self.edit_instructions_list.append(row)

    def on_add_ingredient(self, button):
        text = self.add_ingredient_entry.get_text().strip()
        if text:
            self.current_recipe["recipeIngredient"].append(text)
            self.populate_edit_screen()
            self.add_ingredient_entry.set_text("")

    def on_remove_ingredient(self, button, ingredient):
        self.current_recipe["recipeIngredient"].remove(ingredient)
        self.populate_edit_screen()

    def on_add_instruction(self, button):
        text = self.add_instruction_entry.get_text().strip()
        if text:
            self.current_recipe["recipeInstructions"].append(text)
            self.populate_edit_screen()
            self.add_instruction_entry.set_text("")

    def on_remove_instruction(self, button, instruction):
        self.current_recipe["recipeInstructions"].remove(instruction)
        self.populate_edit_screen()

    def on_save_edit(self, button):
        # Save changes to disk
        filepath = self.current_recipe.get("_filepath")
        if filepath:
            try:
                # Remove the _filepath key before saving
                data_to_save = dict(self.current_recipe)
                data_to_save.pop("_filepath", None)
                with open(filepath, "w") as f:
                    json.dump(data_to_save, f, ensure_ascii=False, indent=2)
            except Exception as e:
                print(f"Error saving recipe: {e}")
        self.show_recipe(self.current_recipe)
        self.update_header_bar(show_back=True)
        self.stack.set_visible_child_name("details")

    def on_back(self, *args):
        self.update_header_bar(show_back=False)
        self.stack.set_visible_child_name("list")

    def update_header_bar(self, show_back):
        self.back_button.set_visible(show_back)

    def on_choose_folder(self, *args):
        dialog = Gtk.FileDialog()
        dialog.set_title("Choose Recipe Folder")
        dialog.set_initial_folder(Gio.File.new_for_path(self.folder) if self.folder else None)

        def on_response(dialog, result):
            try:
                file = dialog.select_folder_finish(result)
                if file:
                    self.folder = file.get_path()
                    self.config["folder"] = self.folder
                    save_config(self.config)
                    self.recipes = load_recipes(self.folder)
                    # Clear and repopulate recipes_list
                    child = self.recipes_list.get_first_child()
                    while child:
                        next_child = child.get_next_sibling()
                        self.recipes_list.remove(child)
                        child = next_child
                    for recipe in self.recipes:
                        row = Adw.ActionRow(title=recipe.get("name", "Unnamed"))
                        row.set_activatable(True)
                        row.connect("activated", self.on_recipe_activated, recipe)
                        self.recipes_list.append(row)
            except Exception as e:
                print("Folder selection failed:", e)

        dialog.select_folder(self, None, on_response)

    def show_message(self, message, title="Info"):
        dialog = Gtk.MessageDialog(
            transient_for=self,
            modal=True,
            message_type=Gtk.MessageType.INFO,
            buttons=Gtk.ButtonsType.OK,
            text=title,
        )
        dialog.format_secondary_text(message)
        dialog.connect("response", lambda d, r: d.destroy())
        dialog.show()

    def about(self, *args):
        about = Adw.AboutWindow(
            transient_for=self,
            application_name="Nextcloud Cookbook Viewer",
            application_icon="restaurant-symbolic",  # Use your icon name
            developer_name="LuigidaySofts",
            version=str(currentver),
            copyright="© 2025 LuigidaySofts",
            website="https://github.com/luigiday/NC-Cookbook-GTK",
            issue_url="https://github.com/luigiday/NC-Cookbook-GTK/issues",
            comments="A simple little GTK4-libadwaita app to display and edit your nextcloud cookbook recipies that are in a local sync folder to your NC server.",
        )
        about.present()

class RecipeApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id="com.LuigidaySofts.NextcloudCookbookViewer")

    def do_activate(self):
        win = RecipeViewer(self)
        win.present()

if __name__ == "__main__":
    Adw.init()
    app = RecipeApp()
    app.run()