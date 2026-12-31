// Site navigation: mobile accordion menu and desktop mega-menu panels.

const navigation = document.querySelector(".site-navigation");

if (navigation) {
  const menuToggle = navigation.querySelector(".site-navigation__toggle");
  const menuLabel = menuToggle ? menuToggle.querySelector("[data-menu-label]") : null;
  const menu = navigation.querySelector(".site-navigation__menu");
  const menuItems = Array.from(navigation.querySelectorAll("[data-nav-item]"));
  const dropdowns = menuItems.filter((item) => item.querySelector("[data-nav-toggle]"));
  const desktopLayout = window.matchMedia("(min-width: 60.001rem)");
  const hoverNavigation = window.matchMedia(
    "(min-width: 60.001rem) and (hover: hover) and (pointer: fine)",
  );
  let escapeFocusTrigger = null;
  let hoverPreviewItem = null;

  // Opens or closes one dropdown panel and keeps its aria-expanded attribute in sync.
  function setDropdownOpen(item, isOpen) {
    const trigger = item.querySelector("[data-nav-toggle]");
    item.classList.toggle("is-open", isOpen);
    if (trigger) {
      trigger.setAttribute("aria-expanded", String(isOpen));
    }
    if (!isOpen && hoverPreviewItem === item) {
      hoverPreviewItem = null;
    }
  }

  // Closes every dropdown except the one passed in (used when switching between menus).
  function closeDropdowns(except) {
    dropdowns.forEach((item) => {
      if (item !== except) {
        setDropdownOpen(item, false);
      }
    });
  }

  // Opens or closes the mobile slide-down menu and updates the button label ("Menu" / "Close").
  function setMenuOpen(isOpen) {
    if (!menu || !menuToggle || !menuLabel) {
      return;
    }

    menu.classList.toggle("is-open", isOpen);
    menuToggle.setAttribute("aria-expanded", String(isOpen));
    menuLabel.textContent = isOpen ? "Close" : "Menu";

    if (!isOpen) {
      closeDropdowns();
    }
  }

  dropdowns.forEach((item) => {
    const trigger = item.querySelector("[data-nav-toggle]");
    if (!trigger) {
      return;
    }

    trigger.addEventListener("click", () => {
      // If hover just opened this panel as a preview, clicking pins it open
      // instead of immediately toggling it closed.
      if (hoverPreviewItem === item && item.classList.contains("is-open")) {
        hoverPreviewItem = null;
        return;
      }

      const willOpen = !item.classList.contains("is-open");
      closeDropdowns(item);
      setDropdownOpen(item, willOpen);
      hoverPreviewItem = null;
    });

    item.addEventListener("pointerenter", (event) => {
      if (hoverNavigation.matches && event.pointerType !== "touch") {
        const wasOpen = item.classList.contains("is-open");
        closeDropdowns(item);
        setDropdownOpen(item, true);
        if (!wasOpen) {
          hoverPreviewItem = item;
        }
      }
    });

    item.addEventListener("pointerleave", () => {
      if (hoverNavigation.matches) {
        window.setTimeout(() => {
          if (!item.matches(":focus-within") && !item.matches(":hover")) {
            setDropdownOpen(item, false);
          }
        }, 80);
      }
    });

    item.addEventListener("focusin", (event) => {
      if (event.target === escapeFocusTrigger) {
        escapeFocusTrigger = null;
        return;
      }

      if (desktopLayout.matches && hoverPreviewItem !== item) {
        closeDropdowns(item);
        setDropdownOpen(item, true);
      }
    });

    item.addEventListener("focusout", () => {
      window.setTimeout(() => {
        if (desktopLayout.matches && !item.matches(":focus-within")) {
          setDropdownOpen(item, false);
        }
      });
    });
  });

  if (menuToggle && menu) {
    menuToggle.addEventListener("click", () => {
      setMenuOpen(!menu.classList.contains("is-open"));
    });
  }

  navigation.addEventListener("pointerleave", () => {
    if (hoverNavigation.matches && !navigation.matches(":focus-within")) {
      closeDropdowns();
    }
  });

  // Allow keyboard users to press Escape to close the active dropdown or mobile menu.
  document.addEventListener("keydown", (event) => {
    if (event.key !== "Escape" || document.querySelector("dialog[open]")) {
      return;
    }

    const openItem = dropdowns.find((item) => item.classList.contains("is-open"));
    if (openItem) {
      event.preventDefault();
      const trigger = openItem.querySelector("[data-nav-toggle]");
      setDropdownOpen(openItem, false);
      if (trigger && document.activeElement !== trigger) {
        escapeFocusTrigger = trigger;
        trigger.focus();
        window.setTimeout(() => {
          if (escapeFocusTrigger === trigger) {
            escapeFocusTrigger = null;
          }
        });
      }
    } else if (menu && menu.classList.contains("is-open")) {
      event.preventDefault();
      setMenuOpen(false);
      if (menuToggle) {
        menuToggle.focus();
      }
    }
  });

  // Close open menus when clicking anywhere outside the navigation bar.
  document.addEventListener("click", (event) => {
    if (!navigation.contains(event.target)) {
      if (menu && menu.classList.contains("is-open")) {
        setMenuOpen(false);
      }
      closeDropdowns();
    }
  });

  // Only reset menu state when crossing the desktop/mobile breakpoint
  // (avoids closing the mobile menu when the browser URL bar resizes on scroll).
  desktopLayout.addEventListener("change", () => {
    setMenuOpen(false);
    closeDropdowns();
  });

  setMenuOpen(false);
}
