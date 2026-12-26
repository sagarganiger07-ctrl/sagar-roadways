"""Selenium tests for the whole site, at computer and phone size.

    python tests/test_site.py                 both sizes, against the site in build/
    python tests/test_site.py Computer        one size (or Phone, or Phone.test_name)
    PART=1/2 python tests/test_site.py Phone  half of the tests, to run the halves side by side
    SITE=https://... python tests/test_site.py   any other address
"""
import http.server, io, os, sys, threading, time, unittest
from PIL import Image
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select, WebDriverWait

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build")


class Server(http.server.ThreadingHTTPServer):
    request_queue_size = 128        # the usual 5 is too few: the page opens more connections at once
    def handle_error(self, *a): pass        # a closing browser drops its connections


class Files(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a): super().__init__(*a, directory=ROOT)
    def log_message(self, *a): pass


SITE = os.environ.get("SITE")
if not SITE:
    server = Server(("127.0.0.1", 0), Files)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    SITE = f"http://127.0.0.1:{server.server_port}/"
BUSES = ["vayu", "bijli", "neela", "agni", "raja"]
GREEN, RED, YELLOW = "rgb(56, 220, 144)", "rgb(229, 104, 92)", "rgb(255, 197, 58)"


class Site:
    phone = False

    # ---------------------------------------------------------------- tools
    @classmethod
    def browser(cls):
        o = webdriver.ChromeOptions()
        for a in ("--headless=new", "--ignore-gpu-blocklist", "--no-first-run", "--window-size=1280,760"):
            o.add_argument(a)
        if cls.phone:
            o.add_experimental_option("mobileEmulation", {"deviceMetrics": {"width": 390, "height": 844, "pixelRatio": 2, "touch": True}})
        o.set_capability("goog:loggingPrefs", {"browser": "ALL"})
        d = webdriver.Chrome(options=o)
        d.set_script_timeout(40)
        return d

    @classmethod
    def setUpClass(cls):
        cls.d = cls.browser()
        cls.addClassCleanup(cls.d.quit)
        cls.d.get(SITE)
        WebDriverWait(cls.d, 100).until(lambda d: d.execute_script("return document.body.dataset.mode==='hero'"))
        WebDriverWait(cls.d, 10).until(lambda d: not d.find_elements(By.ID, "loader"))

    def setUp(self):
        self.js("document.querySelectorAll('dialog[open]').forEach(d=>d.close());localStorage.clear()")
        if self.mode() != "hero":
            self.js("outside()")
            self.until(lambda: self.mode() == "hero")
        self.js("if(riding)ride();const s=document.querySelector('#date');s.selectedIndex=0;date=s.value;choose('vayu')")
        self.until(lambda: self.js("return bus.id") == "vayu")
        time.sleep(.3)

    def js(self, s, *a): return self.d.execute_script(s, *a)
    def el(self, css): return self.d.find_element(By.CSS_SELECTOR, css)
    def mode(self): return self.js("return document.body.dataset.mode")
    def text(self, css): return self.js("return document.querySelector(arguments[0]).textContent.trim()", css)

    def until(self, f, s=15, why=""):
        end = time.time() + s
        while time.time() < end:
            if f(): return
            time.sleep(.08)
        self.fail(why or "waited too long")

    def click(self, css):
        e = self.el(css)
        self.js("arguments[0].scrollIntoView({block:'nearest',inline:'center'})", e)
        self.until(e.is_displayed, 5, css + " is not visible")
        e.click()

    def go_in(self, name="vayu"):
        if self.js("return bus.id") != name: self.click(f'#tabs [data-id="{name}"]')
        time.sleep(.2)
        self.click("#enter")
        self.until(lambda: self.mode() == "aisle", 20, "never got inside")
        time.sleep(.3)

    def seats(self, kind="free"): return self.js("return [...document.querySelectorAll('#map g.'+arguments[0])].map(g=>g.dataset.id)", kind)
    def painted(self, seat): return self.js("const r=document.querySelector(`#map g[data-id=\"${arguments[0]}\"] rect.s`),c=getComputedStyle(r);return c.fill==='none'?c.stroke:c.fill", seat)
    def tap_seat(self, seat): self.click(f'#map g[data-id="{seat}"]')

    def sit(self, seat):
        self.tap_seat(seat)
        self.until(lambda: self.mode() == "seat", 15, f"never sat in {seat}")
        time.sleep(.2)

    def back_to_aisle(self):
        self.click("#toAisle"); self.until(lambda: self.mode() == "aisle"); time.sleep(.4)

    def fill_and_confirm(self, names=("Asha Rao",)):
        for i, n in enumerate(names): self.el(f'#form [name="p{i}"]').send_keys(n)
        self.click("#form button[value=ok]")
        self.until(lambda: "Booking confirmed" in self.text("#form"), 5, "booking was not confirmed")

    def book(self, seat=None):
        """Books one seat the way a visitor does and returns to the aisle."""
        seat = seat or self.seats()[0]
        self.sit(seat); self.click("#book"); self.fill_and_confirm()
        self.click("#form [data-done]")
        self.until(lambda: self.mode() == "aisle"); time.sleep(.5)
        return seat

    def from_above(self):
        """The 3D bus seen from above, without the panel."""
        self.click('#viewSeg [data-view="top"]'); self.until(lambda: self.mode() == "top"); time.sleep(2)
        im = Image.open(io.BytesIO(self.d.get_screenshot_as_png())).convert("RGB")
        top = self.js("return document.querySelector('#aisle').getBoundingClientRect().top/innerHeight")
        return im.crop((0, 0, im.width, int(im.height * top) - 4))

    # ---------------------------------------------------------------- loading screen
    def test_01_loading_bus_never_stops(self):
        """On a very slow connection progress hardly moves; the bus and wheels must keep going."""
        d = self.browser()
        try:
            d.execute_cdp_cmd("Network.enable", {})
            d.get(SITE + "app.js")                     # same site, nothing loading yet
            d.execute_cdp_cmd("Network.emulateNetworkConditions", {"offline": False, "latency": 30, "downloadThroughput": 150_000, "uploadThroughput": 150_000})
            d.set_page_load_timeout(60)
            d.execute_cdp_cmd("Page.navigate", {"url": SITE})
            WebDriverWait(d, 30).until(lambda d: d.execute_script("return document.readyState!=='loading'&&!!document.querySelector('#coach')&&typeof coach!=='undefined'&&coach.classList.contains('on')"))
            time.sleep(3)
            got = d.execute_async_script("""
              const done=arguments[0],c=document.querySelector('#coach'),w=c.querySelector('.wheel img'),m=e=>new DOMMatrix(getComputedStyle(e).transform).m41,s=[];
              const t=setInterval(()=>{s.push([m(c),m(w),!!document.querySelector('#loader:not(.gone)')]);if(s.length>=24){clearInterval(t);done(s)}},250)""")
            self.assertTrue(all(x[2] for x in got), "loading finished too early to test")
            still = sum(abs(a[0] - b[0]) < 2 for a, b in zip(got, got[1:]))
            self.assertEqual(still, 0, f"the bus stood still in {still} of 23 quarter-seconds")
            self.assertGreater(len({round(x[1]) for x in got}), 5, "the wheels stood still")
        finally:
            d.quit()

    def test_02_loader_is_gone_and_page_ready(self):
        self.assertFalse(self.d.find_elements(By.ID, "loader"))
        self.assertIn("Sagar Roadways", self.d.title)
        self.assertGreater(self.js("return document.querySelector('#canvas').width"), 300)

    # ---------------------------------------------------------------- outside
    def test_03_all_five_buses_open(self):
        for b in BUSES[1:] + BUSES[:1]:
            self.click(f'#tabs [data-id="{b}"]')
            self.assertEqual(self.js("return bus.id"), b)
            self.assertEqual(self.text('#tabs [aria-selected=true]').lower(), b)
            self.assertIn(b.capitalize(), self.text("#enter"))
            self.assertRegex(self.text("#facts"), r"\d+ of \d+")

    def test_04_arrows_and_keyboard_change_bus(self):
        self.click("#next"); self.assertEqual(self.js("return bus.id"), "bijli")
        self.click("#prev"); self.assertEqual(self.js("return bus.id"), "vayu")
        self.js("document.activeElement.blur()")
        self.el("body").send_keys(Keys.ARROW_RIGHT); self.assertEqual(self.js("return bus.id"), "bijli")

    def test_05_start_and_stop_driving(self):
        self.click("#ride"); self.assertEqual(self.text("#ride"), "Stop driving")
        self.click("#ride"); self.assertEqual(self.text("#ride"), "Start driving")

    def test_06_sound_button(self):
        if not self.el("#sound").is_displayed(): self.skipTest("no sound button at this size")
        self.click("#sound"); self.assertEqual(self.text("#sound"), "Sound on")
        self.click("#sound"); self.assertEqual(self.text("#sound"), "Sound off")

    def test_07_contact_email(self):
        self.assertEqual(self.el("footer a").get_attribute("href"), "mailto:sagarganiger07@gmail.com")

    def test_08_page_fits_the_screen(self):
        self.assertLessEqual(self.js("return document.documentElement.scrollWidth-innerWidth"), 0)
        r = self.js("const r=document.querySelector('#hero').getBoundingClientRect();return [r.left,r.right-innerWidth,r.bottom-innerHeight]")
        self.assertTrue(r[0] >= 0 and r[1] <= 0 and r[2] <= 0, r)

    # ---------------------------------------------------------------- inside
    def test_09_go_in_and_out(self):
        self.go_in(); self.assertTrue(self.el("#aisle").is_displayed())
        self.click("#leave"); self.until(lambda: self.mode() == "hero")

    def test_10_seat_colours_and_key(self):
        self.go_in()
        self.assertEqual(self.painted(self.seats("free")[0]), GREEN)
        self.assertEqual(self.painted(self.seats("taken")[0]), RED)
        self.assertEqual(self.js("return [...document.querySelectorAll('.key li')].map(l=>l.textContent+getComputedStyle(l).getPropertyValue('--c').trim())"),
                         ["Free#38dc90", "Booked#e5685c", "Yours#ffc53a"])

    def test_11_booked_seat_is_refused(self):
        self.go_in(); s = self.seats("taken")[0]; self.tap_seat(s)
        self.until(lambda: f"{s} is already booked" in self.text("#hint"), 3)
        self.assertEqual(self.mode(), "aisle")

    def test_12_view_from_above_and_walk(self):
        self.go_in()
        self.click('#viewSeg [data-view="top"]'); self.until(lambda: self.mode() == "top")
        self.click('#viewSeg [data-view="aisle"]'); self.until(lambda: self.mode() == "aisle")
        self.js("const w=document.querySelector('#walk');w.value=.7;w.dispatchEvent(new Event('input'))")
        self.assertAlmostEqual(self.js("return walk"), .7, places=2)

    def test_13_upper_deck(self):
        b = self.js("return buses.find(b=>b.seats.some(s=>s.deck==='upper')).id")
        self.go_in(b); low = self.seats("free")
        self.click('#deckSeg [data-deck="upper"]')
        self.until(lambda: self.seats("free") and self.seats("free") != low, 10, "upper deck seats never showed")

    def test_14_sit_and_see_the_ticket(self):
        self.go_in(); s = self.seats()[0]; self.sit(s)
        self.assertIn(f"Book {s} for ₹", self.text("#book")); self.assertIn(s, self.text("#pass"))
        self.back_to_aisle()

    # ---------------------------------------------------------------- picking and booking
    def test_15_picked_seat_is_yellow_and_can_be_removed(self):
        self.go_in(); s = self.seats()[0]; self.sit(s)
        self.click("#add"); self.until(lambda: self.mode() == "aisle"); time.sleep(.4)
        self.assertEqual(self.painted(s), YELLOW)
        self.click(f'#picked [data-un="{s}"]'); time.sleep(.4)
        self.assertEqual(self.painted(s), GREEN)

    def test_16_names_are_required(self):
        self.go_in(); self.sit(self.seats()[0]); self.click("#book")
        self.click("#form button[value=ok]"); time.sleep(.2)
        self.assertNotIn("Booking confirmed", self.text("#form"))
        self.assertEqual(self.js("return JSON.parse(localStorage.getItem('sagar-trips')||'[]').length"), 0)
        self.click("#form [data-close]")

    def test_17_booked_seat_turns_yellow(self):
        self.go_in(); s = self.book()
        self.assertEqual(self.painted(s), YELLOW, f"{s} was booked by this visitor but is not yellow")
        self.assertIn(s, self.seats("mine"))

    def test_18_booked_seat_is_yellow_in_3d(self):
        self.go_in(); s = self.seats()[0]          # front row: also proves the header does not cover it
        before = self.from_above()
        self.click('#viewSeg [data-view="aisle"]'); self.until(lambda: self.mode() == "aisle"); time.sleep(.5)
        self.book(s)
        after = self.from_above()
        yellow = lambda p: p[0] > 170 and p[1] > 130 and p[2] < 120 and p[0] > p[1]
        n = sum(yellow(q) and not yellow(p) for p, q in zip(before.get_flattened_data(), after.get_flattened_data()))
        self.assertGreater(n, 120, f"no yellow seat in the 3D bus ({n} new yellow pixels)")

    def test_19_own_seat_explains_itself(self):
        self.go_in(); s = self.book(); self.tap_seat(s)
        self.until(lambda: f"{s} is your seat" in self.text("#hint"), 3, "no message for your own seat")
        self.assertIn("yours", self.el(f'#map g[data-id="{s}"]').get_attribute("aria-label"))

    def test_20_yellow_only_on_the_day_booked(self):
        self.go_in(); s = self.book()
        self.click("#leave"); self.until(lambda: self.mode() == "hero"); time.sleep(.5)
        Select(self.el("#date")).select_by_index(1)
        self.go_in(); self.assertNotEqual(self.painted(s), YELLOW)
        self.click("#leave"); self.until(lambda: self.mode() == "hero"); time.sleep(.5)
        Select(self.el("#date")).select_by_index(0)
        self.go_in(); self.assertEqual(self.painted(s), YELLOW)

    def test_21_two_seats_in_one_booking(self):
        self.go_in(); a, b = self.seats()[:2]
        self.sit(a); self.click("#add"); self.until(lambda: self.mode() == "aisle"); time.sleep(.4)
        self.sit(b); self.click("#add"); self.until(lambda: self.mode() == "aisle"); time.sleep(.4)
        want = self.js("return '₹'+[arguments[0],arguments[1]].reduce((t,i)=>t+seatOf(i).price,0).toLocaleString('en-IN')", a, b)
        self.assertEqual(self.text("#total"), want)
        self.click("#continue"); self.fill_and_confirm(("Asha Rao", "Ravi Rao")); self.click("#form [data-done]"); time.sleep(.4)
        self.assertEqual([self.painted(a), self.painted(b)], [YELLOW, YELLOW])

    def test_22_trip_is_listed_and_cancel_frees_the_seat(self):
        self.go_in(); s = self.book()
        self.click("#leave"); self.until(lambda: self.mode() == "hero"); time.sleep(.4)
        self.click("#trips"); t = self.text("#tripList")
        self.assertIn("Asha Rao", t); self.assertIn(s, t)
        self.click("#tripList [data-cancel]"); self.assertIn("No trips yet", self.text("#tripList"))
        self.click("#tripList [data-close]"); time.sleep(.3)
        self.go_in(); self.assertEqual(self.painted(s), GREEN)

    def test_23_seats_left_goes_down(self):
        left = lambda: int(self.js("return bus.seats.length-taken.size"))
        n = left(); self.go_in(); self.book(); self.assertEqual(left(), n - 1)

    def test_24_booking_works_in_every_bus(self):
        for b in BUSES:
            with self.subTest(bus=b):
                self.go_in(b); s = self.book(); self.assertEqual(self.painted(s), YELLOW)
                self.click("#leave"); self.until(lambda: self.mode() == "hero"); time.sleep(1.8)

    def test_25_yellow_after_coming_back(self):
        """Close the site, open it again: your seat is still yellow."""
        self.go_in(); s = self.book()
        self.d.refresh()
        self.until(lambda: self.mode() == "hero", 100); self.until(lambda: not self.d.find_elements(By.ID, "loader"))
        self.js("choose('vayu')"); time.sleep(2)
        self.go_in(); self.assertEqual(self.painted(s), YELLOW)

    def test_26_no_errors_in_the_browser(self):
        bad = [e["message"][:200] for e in self.d.get_log("browser") if e["level"] == "SEVERE"]
        self.assertEqual(bad, [])


class Computer(Site, unittest.TestCase): pass
class Phone(Site, unittest.TestCase): phone = True


def run():
    part, of = map(int, os.environ.get("PART", "1/1").split("/"))
    names = [a for a in sys.argv[1:] if not a.startswith("-")] or ["Computer", "Phone"]
    flat = lambda s: [t for x in s for t in flat(x)] if isinstance(s, unittest.TestSuite) else [s]
    for t in names:
        tests = flat(unittest.defaultTestLoader.loadTestsFromName(t, sys.modules[__name__]))
        yield from (t for i, t in enumerate(tests) if i % of == part - 1 or "no_errors" in t.id())


if __name__ == "__main__":
    result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(run()))
    sys.exit(not result.wasSuccessful())
