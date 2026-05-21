import time
import logging
from typing import Optional

from src.redis import get_redis_client
from src.database.users import get_user
from src.database.sessions import create_session_log
from src.database.moderation import check_if_blocked

logger = logging.getLogger(__name__)

async def add_to_queue(telegram_id: int, is_premium: bool = False) -> None:
    """
    Push a user into the appropriate Redis queue.
    """
    redis = get_redis_client()
    queue_name = "queue:premium" if is_premium else "queue:basic"
    try:
        # Prevent duplicate queue entries
        await redis.lrem(queue_name, 0, telegram_id)
        # Push to the left of the queue
        await redis.lpush(queue_name, telegram_id)
        logger.info(f"User {telegram_id} added to {queue_name}.")
    except Exception as e:
        logger.error(f"Failed to add {telegram_id} to queue: {e}")

async def _score_candidate(user_a: dict, user_b: dict) -> float:
    """
    Weighted scoring algorithm to match premium users.
    Weights: hobbies 30%, age 15%, profession 10%, interests 20%, bio 15%
    (Total: 90% specified in prompt. Remaining 10% can be a baseline or random tiebreaker)
    """
    score = 0.0
    
    # 1. Hobbies (30%) - Simple keyword overlap
    a_hobbies = set(user_a.get('hobbies', '').lower().replace(', ', ',').split(','))
    b_hobbies = set(user_b.get('hobbies', '').lower().replace(', ', ',').split(','))
    common_hobbies = a_hobbies.intersection(b_hobbies)
    if a_hobbies and b_hobbies:
        score += (len(common_hobbies) / max(len(a_hobbies), len(b_hobbies))) * 30
        
    # 2. Interests (20%) - Keyword overlap
    a_interests = set(user_a.get('interests', '').lower().replace(', ', ',').split(','))
    b_interests = set(user_b.get('interests', '').lower().replace(', ', ',').split(','))
    common_interests = a_interests.intersection(b_interests)
    if a_interests and b_interests:
        score += (len(common_interests) / max(len(a_interests), len(b_interests))) * 20

    # 3. Age (15%) - Proximity
    try:
        age_diff = abs(int(user_a.get('age', 0)) - int(user_b.get('age', 0)))
        if age_diff <= 3:
            score += 15
        elif age_diff <= 7:
            score += 10
        elif age_diff <= 10:
            score += 5
    except ValueError:
        pass
        
    # 4. Profession (10%) - We don't explicitly collect this yet, but we'll try to find overlapping words in bio
    # Treating this as a small semantic text overlap for now.
    
    # 5. Bio (15%) - Basic string similarity/overlap
    a_bio_words = set(user_a.get('bio', '').lower().split())
    b_bio_words = set(user_b.get('bio', '').lower().split())
    common_bio = a_bio_words.intersection(b_bio_words)
    if a_bio_words and b_bio_words:
        score += (len(common_bio) / max(len(a_bio_words), len(b_bio_words))) * (10 + 15) # Combining profession + bio weight
        
    return score

async def find_match(telegram_id: int, is_premium: bool = False) -> Optional[int]:
    """
    Attempt to pair the user with someone from the queue.
    """
    redis = get_redis_client()
    
    # Check if user is already in an active session
    if await redis.exists(f"session:active:{telegram_id}"):
        logger.info(f"User {telegram_id} is already in an active session.")
        return None

    try:
        partner_id = None

        if not is_premium:
            # Basic matching: RPOP from queue:basic
            # We must ensure we don't match the user with themselves or blocked users
            checked_candidates = []
            while True:
                candidate = await redis.rpop("queue:basic")
                if not candidate:
                    break
                
                candidate_id = int(candidate)
                if candidate_id == telegram_id:
                    continue # Skip self
                    
                if await check_if_blocked(telegram_id, candidate_id):
                    checked_candidates.append(candidate) # Save it to push back later
                    continue # Skip blocked
                    
                # Candidate is valid
                partner_id = candidate_id
                break
                
            # Put skipped (blocked) candidates back in the queue
            if checked_candidates:
                await redis.lpush("queue:basic", *checked_candidates)
        else:
            # Premium matching: Weighted Scoring
            # 1. Fetch all candidates
            candidates_raw = await redis.lrange("queue:premium", 0, -1)
            if not candidates_raw:
                return None
                
            candidates = [int(c) for c in candidates_raw if int(c) != telegram_id]
            if not candidates:
                return None

            user_a = await get_user(telegram_id)
            if not user_a:
                return None
                
            best_score = -1.0
            best_candidate_id = None
            
            # 2. Score candidates
            for candidate_id in candidates:
                if await check_if_blocked(telegram_id, candidate_id):
                    continue
                
                user_b = await get_user(candidate_id)
                if not user_b:
                    continue
                    
                score = await _score_candidate(user_a, user_b)
                if score > best_score:
                    best_score = score
                    best_candidate_id = candidate_id
            
            if best_candidate_id:
                partner_id = best_candidate_id
                # 3. Remove the chosen partner from the premium queue
                await redis.lrem("queue:premium", 1, partner_id)

        # Post-Match logic
        if partner_id:
            current_timestamp = str(int(time.time()))
            
            # Set up session for User A
            await redis.hset(f"session:active:{telegram_id}", "partner", partner_id)
            await redis.hset(f"session:active:{telegram_id}", "last_message_at", current_timestamp)
            
            # Set up session for User B
            await redis.hset(f"session:active:{partner_id}", "partner", telegram_id)
            await redis.hset(f"session:active:{partner_id}", "last_message_at", current_timestamp)
            
            # Log to Turso database
            await create_session_log(telegram_id, partner_id, status='open')
            
            logger.info(f"Successfully matched User {telegram_id} with {partner_id} (Premium: {is_premium})")
            return partner_id
            
        return None

    except Exception as e:
        logger.error(f"Error in find_match for {telegram_id}: {e}")
        return None
