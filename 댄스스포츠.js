const header = document.getElementById("header");
const nav = document.getElementById("nav");
const menuToggle = document.getElementById("menuToggle");
const navLinks = document.querySelectorAll(".nav a");
const tabBtns = document.querySelectorAll(".tab-btn");
const styleCards = document.querySelectorAll(".style-card");
const contactForm = document.getElementById("contactForm");
const formSuccess = document.getElementById("formSuccess");
const lightbox = document.getElementById("lightbox");
const lightboxClose = document.getElementById("lightboxClose");
const galleryItems = document.querySelectorAll(".gallery-item");

window.addEventListener("scroll", () => {
    header.classList.toggle("scrolled", window.scrollY > 60);
    updateActiveNav();
});

menuToggle.addEventListener("click", () => {
    menuToggle.classList.toggle("open");
    nav.classList.toggle("open");
});

navLinks.forEach((link) => {
    link.addEventListener("click", () => {
        menuToggle.classList.remove("open");
        nav.classList.remove("open");
    });
});

function updateActiveNav() {
    const sections = document.querySelectorAll("section[id]");
    let current = "";

    sections.forEach((section) => {
        const top = section.offsetTop - 120;
        if (window.scrollY >= top) {
            current = section.getAttribute("id");
        }
    });

    navLinks.forEach((link) => {
        link.classList.toggle("active", link.getAttribute("href") === `#${current}`);
    });
}

document.querySelectorAll(".reveal").forEach((el) => {
    new IntersectionObserver(
        (entries) => entries.forEach((e) => e.isIntersecting && e.target.classList.add("visible")),
        { threshold: 0.15 }
    ).observe(el);
});

tabBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
        const category = btn.dataset.category;
        tabBtns.forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        styleCards.forEach((card) => {
            const match = category === "all" || card.dataset.category === category;
            card.classList.toggle("hidden", !match);
        });
    });
});

contactForm.addEventListener("submit", (e) => {
    e.preventDefault();
    formSuccess.classList.add("show");
    contactForm.reset();
    setTimeout(() => formSuccess.classList.remove("show"), 4000);
});

galleryItems.forEach((item) => {
    item.addEventListener("click", () => {
        document.getElementById("lightboxEmoji").textContent = item.dataset.emoji;
        document.getElementById("lightboxTitle").textContent = item.dataset.label;
        document.getElementById("lightboxDesc").textContent = item.dataset.desc;
        lightbox.classList.add("open");
    });
});

lightboxClose.addEventListener("click", () => lightbox.classList.remove("open"));
lightbox.addEventListener("click", (e) => { if (e.target === lightbox) lightbox.classList.remove("open"); });
document.addEventListener("keydown", (e) => { if (e.key === "Escape") lightbox.classList.remove("open"); });

document.querySelectorAll(".stat-num").forEach((el) => {
    new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
            if (!entry.isIntersecting) return;
            const target = parseInt(el.dataset.target, 10);
            let current = 0;
            const step = Math.ceil(target / 40);
            const timer = setInterval(() => {
                current += step;
                if (current >= target) { current = target; clearInterval(timer); }
                el.textContent = current + (el.dataset.suffix || "");
            }, 30);
        });
    }, { threshold: 0.5 }).observe(el);
});
