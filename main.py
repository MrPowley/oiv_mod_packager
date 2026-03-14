from xml.dom import minidom
from lxml import etree as ET
from pathlib import Path
import uuid
from dataclasses import dataclass, field
from typing import Final, List
import tkinter as tk
from tkinter import ttk
from tkinter.filedialog import askopenfilename, askdirectory, asksaveasfilename
from tkinter.messagebox import showerror
from tkinter.simpledialog import askstring
from zipfile import ZipFile, ZIP_DEFLATED
from io import BytesIO

from FileSystem import *

PACKAGE_SPEC_VERSION: str = "2.2"

GAMEID_MAP = {
    "GTA V": "Five"
}

_CDATA_START: Final[str] = "__CDATA_START__"
_CDATA_END: Final[str] = "__CDATA_END__"


@dataclass
class Author:
    name: str = ""
    action_link: str = ""
    web: str = ""
    facebook: str = ""
    twitter: str = ""
    youtube: str = ""


@dataclass
class Footer:
    title: str = ""
    link: str = ""

    def any(self) -> bool:
        return bool(self.title or self.link)


@dataclass
class ShortDescription:
    text: str = ""
    footer: Footer = field(default_factory=Footer)

    def any(self) -> bool:
        return bool(self.text or self.footer.any())


@dataclass
class LargeDescription:
    text: str = ""
    title: str = ""
    footer: Footer = field(default_factory=Footer)

    def any(self) -> bool:
        return bool(self.text or self.title or self.footer.any())


@dataclass
class License:
    text: str = ""
    footer: Footer = field(default_factory=Footer)

    def any(self) -> bool:
        return bool(self.text or self.footer.any())


@dataclass
class Version:
    major: int = 1
    minor: int = 0
    tag: str = "Stable"


class Package:
    def __init__(self, spec_version: str = PACKAGE_SPEC_VERSION) -> None:
        self.root: ET.Element = ET.Element("package")
        self.make_tree()
        # Package attributes
        self.spec_version: str = spec_version
        self.id: str = "{" + str(uuid.uuid4()).upper() + "}"
        self.target_game: str = "Five"

        # Metadata
        self.name: str = ""
        self.version: Version = Version()

        self.author: Author = Author()
        self.short_description: ShortDescription
        self.large_description: LargeDescription

        self.license: License

        self.black_text: bool = False
        self.background_color: str = "$FF23366A"
        self.background_icon_color: str = "$FF3B5998"

        self.content: Node = Node("root", "folder", path=Path("root"))

    def make_tree(self) -> None:
        # Sub Metadata
        # Name
        self.name_el: ET.Element = ET.Element("name")

        # Sub Version
        self.major_el: ET.Element = ET.Element("major")
        self.minor_el: ET.Element = ET.Element("minor")
        self.tag_el: ET.Element = ET.Element("tag")

        # Version
        self.version_el: ET.Element = ET.Element("version")
        self.version_el.append(self.major_el)
        self.version_el.append(self.minor_el)
        self.version_el.append(self.tag_el)

        # Sub Author
        self.display_name_el: ET.Element = ET.Element("displayName")

        # Author
        self.author_el: ET.Element = ET.Element("author")
        self.author_el.append(self.display_name_el)

        self.description_el: ET.Element = ET.Element("description")

        # Metadata
        self.metadata_el: ET.Element = ET.Element("metadata")
        self.metadata_el.append(self.name_el)
        self.metadata_el.append(self.version_el)
        self.metadata_el.append(self.author_el)
        self.metadata_el.append(self.description_el)

        # Colors
        self.headerBackground_el: ET.Element = ET.Element("headerBackground")
        self.iconBackground_el: ET.Element = ET.Element("iconBackground")

        self.colors_el: ET.Element = ET.Element("colors")
        self.colors_el.append(self.headerBackground_el)
        self.colors_el.append(self.iconBackground_el)

        # Content
        self.content_el: ET.Element = ET.Element("content")

        self.root.append(self.metadata_el)
        self.root.append(self.colors_el)
        self.root.append(self.content_el)

    def build(self) -> BytesIO:
        self.build_metadata()
        self.build_content(self.content_el, self.content)
        xml_buffer = self.save()

        return xml_buffer

    def build_metadata(self) -> None:
        # Package attributes
        self.root.set("version", self.spec_version)
        self.root.set("id", self.id)
        self.root.set("target", self.target_game)

        # Package Name
        self.name_el.text = self.name

        self.major_el.text = str(self.version.major)
        self.minor_el.text = str(self.version.minor)
        self.tag_el.text = str(self.version.tag)

        self.display_name_el.text = self.author.name
        self.conditional_element(
            self.author_el, "actionLink", self.author.action_link)
        self.conditional_element(self.author_el, "web", self.author.web)
        self.conditional_element(
            self.author_el, "facebook", self.author.facebook)
        self.conditional_element(
            self.author_el, "twitter", self.author.twitter)
        self.conditional_element(
            self.author_el, "youtube", self.author.youtube)

        self.description_el.text = ET.CDATA(self.short_description.text)
        if self.short_description.footer.link:
            self.description_el.set(
                "footerLink", self.short_description.footer.link)
        if self.short_description.footer.title:
            self.description_el.set(
                "footerLinkTitle", self.short_description.footer.title)

        if self.large_description.any():
            large_description_el: ET.Element = ET.Element("largeDescription")
            if self.large_description.title:
                large_description_el.set(
                    "displayName", self.large_description.title)
            if self.large_description.footer.link:
                large_description_el.set(
                    "footerLink", self.large_description.footer.link)
            if self.large_description.footer.title:
                large_description_el.set(
                    "footerLinkTitle", self.large_description.footer.title)
            if self.large_description.text:
                large_description_el.text = ET.CDATA(
                    self.large_description.text)

            self.metadata_el.append(large_description_el)

        if self.license.any():
            license_el: ET.Element = ET.Element("licence")
            if self.license.footer.link:
                license_el.set("footerLink", self.license.footer.link)
            if self.license.footer.title:
                license_el.set("footerLinkTitle", self.license.footer.title)
            if self.license.text:
                license_el.text = ET.CDATA(self.license.text)

            print("license")
            self.metadata_el.append(license_el)

        self.headerBackground_el.set("useBlackTextColor", str(self.black_text))
        self.headerBackground_el.text = self.background_color
        self.iconBackground_el.text = self.background_icon_color

    def build_content(
        self,
        parent_element: ET.Element,
        item: Node,
        prefix_path: Path = Path("root")
        ) -> None:
        
        item_path = item.path.relative_to(prefix_path)
        
        if item.type == "file":            
            file_el: ET.Element = ET.Element("add")
            file_el.set("source", str(Path(str(item.id), item.name)))
            file_el.text = str(item_path)
            
            parent_element.append(file_el)
        elif item.type == "archive":
            archive_el: ET.Element = ET.Element("archive")
            archive_el.set("path", str(item_path))
            archive_el.set("createIfNotExists", "True")
            archive_el.set("type", "RPF7")
            
            for child in item.children:
                self.build_content(archive_el, child, item.path)

            parent_element.append(archive_el)
        elif item.type == "folder":
            for child in item.children:
                self.build_content(parent_element, child, prefix_path)

    def conditional_element(self, parent_el: ET.Element, child: str, condition: str) -> None:
        """Checks if the condition string is valid, if so, it adds a child element to the parent and sets its text to the condition used

        Args:
            parent_el (ET.Element): parent element
            child (str): child element name
            condition (str): condition string
        """
        if condition:
            child_el: ET.Element = ET.Element(child)
            child_el.text = condition
            parent_el.append(child_el)

    # def format_text_block(self, text: str):
    #     """Returns the input text, formatted"""
    #     return "<![CDATA[" + text + "]]>"

    def save(self) -> BytesIO:
        """Saves the formatted XML to file"""
        buffer: BytesIO = BytesIO()

        tree: ET.ElementTree = ET.ElementTree(self.root)
        tree.write(
            buffer,
            encoding="utf-8",
            pretty_print=True,
            xml_declaration=True
        )
        return buffer


class GUI:
    def __init__(self) -> None:
        self.files: list[tuple[Path, str]] = []  # Path & str uuid
        self.package: Package = Package()

        self.root = tk.Tk()

        self.required_style = ttk.Style()
        self.required_style.configure("req.TLabel", foreground="red")

        self.notebook = ttk.Notebook()
        self.notebook.pack(expand=True, fill=tk.BOTH)

        # General Page ==================================
        self.general_page = ttk.Frame(self.notebook)

        # Frames -------------------
        self.general_left = ttk.Frame(self.general_page)
        self.general_left.pack(side=tk.LEFT, fill=tk.BOTH, padx=10, pady=10)

        self.general_right = ttk.Frame(self.general_page)
        self.general_right.pack(
            side=tk.LEFT, fill=tk.BOTH, padx=10, pady=10, expand=True)

        # Widgets -----------------------
        # Package Name
        self.name_label = ttk.Label(
            self.general_left, text="Package name (Required)")
        self.name_label.pack(pady=5)

        self.name_entry = ttk.Entry(self.general_right)
        self.name_entry.pack(pady=5, side=tk.TOP, fill=tk.X)

        # Game selector
        self.game_label = ttk.Label(self.general_left, text="Game (Required)")
        self.game_label.pack(pady=5)

        self.game_var = tk.StringVar()
        self.games_list = ("GTA V",)

        self.game_optionmenu = ttk.OptionMenu(
            self.general_right, self.game_var, self.games_list[0], *self.games_list)
        self.game_optionmenu.pack(pady=5)

        # Version selector
        self.version_label = ttk.Label(
            self.general_left, text="Version (Required)")
        self.version_label.pack(pady=5)

        self.version_frame = ttk.Frame(self.general_right)
        self.version_frame.pack()

        self.version_major_var = tk.IntVar()
        self.version_major_var.set(0)
        self.version_major = ttk.Spinbox(
            self.version_frame, from_=0, to=9999, textvariable=self.version_major_var, width=7)
        self.version_major.pack(side=tk.LEFT)

        ttk.Label(self.version_frame, text=" . ").pack(side=tk.LEFT)  # Spacing

        self.version_minor_var = tk.IntVar()
        self.version_minor_var.set(1)
        self.version_minor = ttk.Spinbox(
            self.version_frame, from_=0, to=9999, textvariable=self.version_minor_var, width=7)
        self.version_minor.pack(side=tk.LEFT)

        ttk.Label(self.version_frame, text=" . ").pack(side=tk.LEFT)  # Spacing

        self.tag_var = tk.StringVar()
        self.tags_list = ("Testing", "Alpha", "Beta", "Stable")

        self.version_tag_optionmenu = ttk.OptionMenu(
            self.version_frame, self.tag_var, self.tags_list[0], *self.tags_list)
        self.version_tag_optionmenu.pack(side=tk.LEFT)

        # Author Page ==================================
        self.author_page = ttk.Frame(self.notebook)

        self.author_body = ttk.Frame(self.author_page)
        self.author_body.pack(fill=tk.BOTH, expand=True)

        self.author_left = ttk.Frame(self.author_body)
        self.author_left.pack(side=tk.LEFT, fill=tk.BOTH, padx=10, pady=10)

        self.author_right = ttk.Frame(self.author_body)
        self.author_right.pack(side=tk.LEFT, fill=tk.BOTH,
                               padx=10, pady=10, expand=True)

        # Widgets -------------------------------
        self.author_name_label = ttk.Label(
            self.author_left, text="Name (Required)")
        self.author_name_label.pack(pady=6)

        self.author_name_entry = ttk.Entry(self.author_right)
        self.author_name_entry.pack(pady=5, side=tk.TOP, fill=tk.X)

        self.author_link_label = ttk.Label(self.author_left, text="Link")
        self.author_link_label.pack(pady=6)

        self.author_link_entry = ttk.Entry(self.author_right)
        self.author_link_entry.pack(pady=5, side=tk.TOP, fill=tk.X)

        self.author_website_label = ttk.Label(self.author_left, text="Website")
        self.author_website_label.pack(pady=6)

        self.author_website_entry = ttk.Entry(self.author_right)
        self.author_website_entry.pack(pady=5, side=tk.TOP, fill=tk.X)

        self.author_facebook_label = ttk.Label(
            self.author_left, text="Facebook")
        self.author_facebook_label.pack(pady=6)

        self.author_facebook_entry = ttk.Entry(self.author_right)
        self.author_facebook_entry.pack(pady=5, side=tk.TOP, fill=tk.X)

        self.author_twitter_label = ttk.Label(self.author_left, text="Twitter")
        self.author_twitter_label.pack(pady=6)

        self.author_twitter_entry = ttk.Entry(self.author_right)
        self.author_twitter_entry.pack(pady=5, side=tk.TOP, fill=tk.X)

        self.author_youtube_label = ttk.Label(self.author_left, text="Youtube")
        self.author_youtube_label.pack(pady=6)

        self.author_youtube_entry = ttk.Entry(self.author_right)
        self.author_youtube_entry.pack(pady=5, side=tk.TOP, fill=tk.X)

        # Short Description Page =============================================
        self.short_description_page = ttk.Frame(self.notebook)

        self.short_description_left = ttk.Frame(self.short_description_page)
        self.short_description_left.pack(
            side=tk.LEFT, fill=tk.BOTH, padx=10, pady=10)

        self.short_description_right = ttk.Frame(self.short_description_page)
        self.short_description_right.pack(
            side=tk.LEFT, fill=tk.BOTH, padx=10, pady=10, expand=True)

        # Short desc
        self.short_desc_label = ttk.Label(
            self.short_description_left, text="Description (Required)")
        self.short_desc_label.pack(pady=5)

        self.short_desc_entry = tk.Text(
            self.short_description_right, width=40, height=3)
        self.short_desc_entry.pack(pady=5)

        ttk.Label(self.short_description_left).pack(
            pady=8)  # Empty label for spacing

        # Short desc footer
        self.short_desc_footer_label = ttk.Label(
            self.short_description_left, text="Description footer title")
        self.short_desc_footer_label.pack(pady=5)

        self.short_desc_footer_entry = ttk.Entry(self.short_description_right)
        self.short_desc_footer_entry.pack(pady=5, fill=tk.X)

        # Short desc footer link
        self.short_desc_footer_link_label = ttk.Label(
            self.short_description_left, text="Description footer link")
        self.short_desc_footer_link_label.pack(pady=5)

        self.short_desc_footer_link_entry = ttk.Entry(
            self.short_description_right)
        self.short_desc_footer_link_entry.pack(pady=5, fill=tk.X)

        # Long description page =======================================================================
        self.long_description_page = ttk.Frame(self.notebook)

        self.long_description_left = ttk.Frame(self.long_description_page)
        self.long_description_left.pack(
            side=tk.LEFT, fill=tk.BOTH, padx=10, pady=10)

        self.long_description_right = ttk.Frame(self.long_description_page)
        self.long_description_right.pack(
            side=tk.LEFT, fill=tk.BOTH, padx=10, pady=10, expand=True)

        self.long_desc_title_label = ttk.Label(
            self.long_description_left, text="Description title")
        self.long_desc_title_label.pack(pady=5)

        self.long_desc_title_entry = ttk.Entry(self.long_description_right)
        self.long_desc_title_entry.pack(pady=5, fill=tk.X)

        # long desc
        self.long_desc_label = ttk.Label(
            self.long_description_left, text="Description")
        self.long_desc_label.pack(pady=5)

        self.long_desc_entry = tk.Text(
            self.long_description_right, width=40, height=3)
        self.long_desc_entry.pack(pady=5)

        ttk.Label(self.long_description_left).pack(
            pady=8)  # Empty label for spacing

        # long desc footer
        self.long_desc_footer_label = ttk.Label(
            self.long_description_left, text="Description footer title")
        self.long_desc_footer_label.pack(pady=5)

        self.long_desc_footer_entry = ttk.Entry(self.long_description_right)
        self.long_desc_footer_entry.pack(pady=5, fill=tk.X)

        # long desc footer link
        self.long_desc_footer_link_label = ttk.Label(
            self.long_description_left, text="Description footer link")
        self.long_desc_footer_link_label.pack(pady=5)

        self.long_desc_footer_link_entry = ttk.Entry(
            self.long_description_right)
        self.long_desc_footer_link_entry.pack(pady=5, fill=tk.X)

        # License ==================================================================
        self.license_page = ttk.Frame(self.notebook)

        self.license_left = ttk.Frame(self.license_page)
        self.license_left.pack(side=tk.LEFT, fill=tk.BOTH, padx=10, pady=10)

        self.license_right = ttk.Frame(self.license_page)
        self.license_right.pack(
            side=tk.LEFT, fill=tk.BOTH, padx=10, pady=10, expand=True)

        # Short desc
        self.license_label = ttk.Label(self.license_left, text="License")
        self.license_label.pack(pady=5)

        self.license_entry = tk.Text(self.license_right, width=40, height=3)
        self.license_entry.pack(pady=5)

        ttk.Label(self.license_left).pack(pady=8)  # Empty label for spacing

        # Short desc footer
        self.license_footer_label = ttk.Label(
            self.license_left, text="License footer title")
        self.license_footer_label.pack(pady=5)

        self.license_footer_entry = ttk.Entry(self.license_right)
        self.license_footer_entry.pack(pady=5, fill=tk.X)

        # Short desc footer link
        self.license_footer_link_label = ttk.Label(
            self.license_left, text="License footer link")
        self.license_footer_link_label.pack(pady=5)

        self.license_footer_link_entry = ttk.Entry(self.license_right)
        self.license_footer_link_entry.pack(pady=5, fill=tk.X)

        # Design page =======================================================
        self.design_page = ttk.Frame(self.notebook)

        ttk.Label(self.design_page, text="WIP").pack(expand=True)

        # Content page ==========================================================
        self.content_page = ttk.Frame(self.notebook)

        self.buttons_frame = ttk.Frame(self.content_page)
        self.buttons_frame.pack(side=tk.TOP, fill=tk.X)

        self.import_file_button = ttk.Button(
            self.buttons_frame, text="Import File", command=self.import_file_dialog)
        self.import_file_button.pack(side=tk.LEFT)

        self.import_folder_button = ttk.Button(
            self.buttons_frame, text="Import Folder", command=self.import_folder)
        self.import_folder_button.pack(side=tk.LEFT)

        self.add_folder_button = ttk.Button(
            self.buttons_frame, text="Add Folder", command=self.add_folder_dialog)
        self.add_folder_button.pack(side=tk.LEFT)

        self.add_archive_button = ttk.Button(
            self.buttons_frame, text="Add Archive", command=self.add_archive_dialog)
        self.add_archive_button.pack(side=tk.LEFT)

        self.remove_button = ttk.Button(
            self.buttons_frame, text="Remove", command=self.remove_item)
        self.remove_button.pack(side=tk.LEFT)

        self.treeview = ttk.Treeview(self.content_page)
        self.treeview.pack(expand=True, fill=tk.BOTH, side=tk.TOP)
        self.tree_root = self.treeview.insert(
            "", tk.END, text="Root", open=True,
            values=("root",))
        self.selected_item = self.tree_root

        self.treeview.bind("<<TreeviewSelect>>", self.select_item)
        self.treeview.bind("<Delete>", self.remove_item)

        self.notebook.add(self.general_page, text="General")
        self.notebook.add(self.author_page, text="Author")
        self.notebook.add(self.short_description_page,
                          text="Short Description")
        self.notebook.add(self.long_description_page, text="Long Description")
        self.notebook.add(self.license_page, text="License")
        self.notebook.add(self.design_page, text="Design")
        self.notebook.add(self.content_page, text="Content")

        self.pack_button = ttk.Button(
            self.root, text="Pack Mod", command=self.pack_mod)
        self.pack_button.pack(anchor=tk.E)

        self.root.mainloop()

    def get_metadata(self):
        self.package.target_game = GAMEID_MAP.get(self.game_var.get(), "Five")

        self.package.name = self.name_entry.get()
        self.package.version = Version(major=self.version_major_var.get(
        ), minor=self.version_minor_var.get(), tag=self.tag_var.get())

        self.package.author = Author(
            name=self.author_name_entry.get(),
            action_link=self.author_link_entry.get(),
            web=self.author_website_entry.get(),
            facebook=self.author_facebook_entry.get(),
            twitter=self.author_twitter_entry.get(),
            youtube=self.author_youtube_entry.get()
        )

        self.package.short_description = ShortDescription(
            self.short_desc_entry.get("1.0", "end-1c"),
            Footer(
                self.short_desc_footer_entry.get(),
                self.short_desc_footer_link_entry.get()
            )
        )

        self.package.large_description = LargeDescription(
            self.long_desc_entry.get("1.0", "end-1c"),
            self.long_desc_title_entry.get(),
            Footer(
                self.long_desc_footer_entry.get(),
                self.long_desc_footer_link_entry.get()
            )
        )

        self.package.license = License(
            self.license_entry.get("1.0", "end-1c"),
            Footer(
                self.license_footer_entry.get(),
                self.license_footer_link_entry.get()
            )
        )

    def import_file(self, file: Path, parent_tvi: str) -> None:

        name = file.name

        uid = uuid.uuid4()

        parent_path: Path = Path(self.treeview.item(parent_tvi, "values")[0])

        child_path = parent_path / name

        node = self.package.content.get_path(parent_path)

        node.add(
            Node(name, "file", id=uid)
        )

        self.treeview.insert(
            parent_tvi,
            tk.END,
            text=name,
            values=(str(child_path),),
            tags=("file",),
        )

        self.files.append((file, str(uid)))

    def import_file_dialog(self):
        if "file" in self.treeview.item(self.selected_item, "tags"):
            return

        path: str = askopenfilename()
        if not path:
            return

        folder: Path = Path(path)
        self.import_file(folder, self.selected_item)

    def import_folder(self):
        if "file" in self.treeview.item(self.selected_item, "tags"):
            return

        path: str = askdirectory()
        if not path:
            return

        folder: Path = Path(path)
        
        def walk_dir(path: Path, parent_tvi):
            for item in path.iterdir():
                if item.is_file():
                    self.import_file(item.absolute(), parent_tvi)
                elif item.is_dir():
                    new_parent_tvi = self.add_folder(item.name, parent_tvi, open_view=False)
                    walk_dir(item, new_parent_tvi)

        walk_dir(folder, self.selected_item)

    def add_folder_dialog(self):
        if "file" in self.treeview.item(self.selected_item, "tags"):
            return

        name = askstring("Folder name", "Enter the folder name")
        if not name:
            return

        self.add_folder(name, self.selected_item)

    def add_folder(self, name: str, parent_tvi: str, open_view = True) -> str:
        """Adds a folder to the treeview with its value being its parent's path + its name

        Args:
            name (str): Name of the folder
            parent (_type_): parent item in the treeview

        Returns:
            str: the inserted element of the treeview
        """
        parent_path: Path = Path(self.treeview.item(parent_tvi, "values")[0])

        child_path = parent_path / name

        node = self.package.content.get_path(parent_path)

        node.add(
            Node(name, "folder")
        )

        element = self.treeview.insert(
            parent_tvi,
            tk.END,
            text=name,
            values=(str(child_path),),
            tags=("folder",),
            open=open_view
        )

        self.focus_item(element)
        return element
    
    def add_archive_dialog(self) -> None:
        if "file" in self.treeview.item(self.selected_item, "tags"):
            return

        name = askstring("Archive name", "Enter the archive name")
        if not name:
            return

        self.add_archive(name)

    def add_archive(self, name: str) -> None:
        """Adds an archive to the treeview with its value being ints parent's path + name

        Args:
            name (str): Name of the archive
            parent (str): parent item in the treeview

        Returns:
            str: the inserted element of the treeview
        """
        parent_tvi = self.selected_item
        parent_path = Path(self.treeview.item(parent_tvi, "values")[0])

        child_path: Path = parent_path / name

        node = self.package.content.get_path(parent_path)

        node.add(
            Node(name, "archive")
        )

        element = self.treeview.insert(
            parent_tvi,
            tk.END,
            text=name,
            values=(str(child_path),),
            tags=("archive",),
            open=True
        )

        self.focus_item(element)

    def focus_item(self, item_id: str) -> None:
        """
        Focuses the item in the treeview

        Args:
            item_id: Identifiant de l'item Treeview.
        """
        self.treeview.focus(item_id)
        self.treeview.selection_set(item_id)
        self.treeview.see(item_id)
        self.selected_item = item_id

    def remove_item(self, _=None) -> None:
        parent_tvi = self.selected_item
        if not parent_tvi:
            return
        
        if self.treeview.next(parent_tvi):
            following_tvi = self.treeview.next(parent_tvi)
        else:
            following_tvi = self.treeview.prev(parent_tvi)
        
        path: Path = Path(self.treeview.item(parent_tvi, "values")[0])
        self.treeview.delete(parent_tvi)
        self.package.content.remove(path)
        
        self.focus_item(following_tvi)
        
    def select_item(self, _):
        self.selected_item = self.treeview.focus()
        print(self.treeview.item(self.selected_item))

    def write_files(self, archive_path: Path, xml_buffer: BytesIO):
        with ZipFile(archive_path, mode="w", compression=ZIP_DEFLATED) as zf:
            for file in self.files:

                zf.write(file[0], Path("content", file[1], file[0].name))

            zf.writestr("assembly.xml", xml_buffer.getvalue())

    def pack_mod(self):
        path: str = asksaveasfilename()
        if not path:
            return

        archive_path: Path = Path(path)
        self.get_metadata()
        xml_buffer: BytesIO = self.package.build()
        self.write_files(archive_path, xml_buffer)

gui = GUI()
