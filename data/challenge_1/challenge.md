# 🎬 Lights, Camera, Analytics!

You’ve just been hired as a data analyst for a major film studio. Your first assignment? **Crack the code on what makes movies truly profitable.**

Some genres explode out of the gate with massive opening weekends (think superhero blockbusters) — but then fade fast. Others start small, gather great reviews, and quietly build momentum over weeks or months. **Your job is to uncover those patterns.**

---

## The Mission

Your studio wants answers to three big questions:

1. **Which genres live and die by their opening week?**
2. **Which genres keep growing over time?**
3. **Do better ratings mean longer-lasting success?**

The insights you uncover could shape **future marketing budgets, release strategies, and even which scripts get the green light.**

---

## Your Data

You’ve got three tables to work with:

- **movies** – `movie_id`, `title`, `genre`, `release_date`, `duration_min`
- **box_office** – `bo_id`, `movie_id`, `box_office_date`, `revenue_millions`, `screens`
- **ratings** – `rating_id`, `movie_id`, `rating_date`, `user_id`, `rating`
