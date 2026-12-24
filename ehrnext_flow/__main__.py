from . import Day, VisitError


def demo():
    with Day() as day:
        day.book("DEMO-0001", "CT-1", 540, 30)
        day.book("DEMO-0002", "CT-1", 570, 30)
        try:
            day.move("DEMO-0002", 1, "CT-1", 555, 30)
        except VisitError as exc:
            print("Move declined:", exc)
        for ticket in ("DEMO-0002", "DEMO-0001"):
            day.advance(ticket, 1, "arrive")
        print("Waiting:", ", ".join(v.ticket for v in day.waiting()))
        day.advance("DEMO-0001", 2, "start")
        day.advance("DEMO-0001", 3, "finish")
        for event in day.history():
            v = event.visit
            print(
                f"{event.number}  {v.ticket}  {v.room}  {v.start // 60:02}:{v.start % 60:02}  {v.state}"
            )


if __name__ == "__main__":
    demo()
