"""
Rule-based LLM for lab environments without API keys.
Returns AIMessages with tool_calls or content so the agent memory loop still runs.
Response style matches the real model: natural, conversational, and context-aware.
"""

import random
import re
import time
import uuid
from typing import Any, List, Optional, Sequence

from langchain_core.callbacks.manager import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    ToolCall,
    ToolMessage,
)
from langchain_core.outputs import ChatGeneration, ChatResult


def _get_content(msg: BaseMessage) -> str:
    if isinstance(msg.content, str):
        return msg.content
    if isinstance(msg.content, list):
        return " ".join(
            (c.get("text", "") if isinstance(c, dict) else str(c) for c in msg.content)
        )
    return str(msg.content or "")


def _last_user_message(messages: List[BaseMessage]) -> Optional[str]:
    """Return the content of the last HumanMessage in the list."""
    for i in range(len(messages) - 1, -1, -1):
        if isinstance(messages[i], HumanMessage):
            return _get_content(messages[i])
    return None


def _looks_like_recall(content: str) -> bool:
    """Return True if this message is asking the agent to retrieve stored information."""
    content_lower = content.lower().strip()
    patterns = [
        r"do you remember",
        r"what do you know",
        r"recall",
        r"what (did i tell you|have i said)",
        r"who (am i|is .+)",
        r"do you know anyone",
        r"thai restaurant",
        r"good spot for dinner",
        r"pick a restaurant",
        r"heading out for dinner",
        r"dinner tonight",
        r"food preferences",
        r"food allergies",
        r"dietary restrictions",
    ]
    return any(re.search(p, content_lower) for p in patterns)


def _looks_like_remember_this(content: str) -> bool:
    """Return True if this message contains information the agent should store."""
    content_lower = content.lower().strip()
    if not content_lower or len(content_lower) < 3:
        return False
    patterns = [
        r"\ballergy\b",
        r"\bpeanut\b",
        r"\bfoodie\b",
        r"\bmy name is\b",
        r"\bi'?m\s+\w+",
        r"\bi am\s+\w+",
        r"\bremember\s+(that|this|it)\b",
        r"\bi (like|love|prefer)\b",
        r"\bi'?m (a|an)\s+\w+",
        r"\b(i am|i'm) (learning|a|an)\b",
    ]
    return any(re.search(p, content_lower) for p in patterns)


def _reply_after_save(saved_content: str, user_message: Optional[str], messages: List[BaseMessage]) -> str:
    """Generate a natural conversational reply after saving memory, matching real model style."""
    content_lower = (saved_content or "").lower()

    if "peanut allergy" in content_lower or "allergy" in content_lower:
        return (
            "Got it! I've saved that information, so I'll always ensure to keep your "
            "peanut allergy in mind when suggesting restaurants and meals. Let me know "
            "if you need any recommendations or help!"
        )

    if "foodie" in content_lower:
        return (
            "Hi Mike! That's awesome to hear. Being open to trying anything makes "
            "exploring food so much fun. If you ever need recommendations or ideas for "
            "something new to try, just let me know!"
        )

    # Generic name-based greeting
    name = None
    m = re.search(r"i'?m\s+(\w+)", saved_content, re.I)
    if m:
        name = m.group(1).strip()

    if name:
        return f"Nice to meet you, {name}! I've noted that. How can I assist you today?"
    return "I've made a note of that. How can I assist you today?"


def _reply_after_retrieve(
    tool_content: str, user_question: Optional[str], messages: List[BaseMessage]
) -> str:
    """Generate a natural reply after retrieving memories, matching real model style."""
    question_lower = (user_question or "").lower()
    has_memories = (
        "retrieved memories" in tool_content.lower()
        and "no relevant" not in tool_content.lower()
    )
    has_allergy = "allergy" in tool_content.lower() or "peanut" in tool_content.lower()

    # Thai restaurant question — check for allergy in retrieved memories
    if "thai restaurant" in question_lower:
        if has_allergy:
            return (
                "For Thai restaurants, it's crucial to be cautious since peanuts are often "
                "used in Thai cuisine. I recommend looking for a restaurant that is known "
                "for being allergy-friendly and clearly communicates their ingredients.\n\n"
                "Here are a few steps you can take:\n"
                "1. **Call Ahead**: Contact the restaurant to discuss their menu and ensure "
                "they can accommodate your allergy.\n"
                "2. **Check for Allergen Policies**: Look for places with clear allergen "
                "information on their website or menu.\n"
                "3. **Seek Reviews**: Search for reviews from other customers who have "
                "allergies to see how well the restaurant manages them.\n\n"
                "If you need help finding specific options, just let me know your location "
                "or any particular preferences!"
            )
        # Mike's Thai restaurant / allergy check — no allergy on record
        return (
            "Since you haven't mentioned any specific food allergies or dietary restrictions "
            "in our past conversations, I assume there are none. However, if there's anything "
            "new you want to share or if you're dining with someone who has specific needs, "
            "just let me know!"
        )

    # Mike: "What's a good spot for dinner tonight?" — retrieved foodie preference
    # (checked before the general dinner branch to avoid early match on "dinner tonight")
    if "good spot for dinner" in question_lower:
        return (
            "Since you're open to trying anything, you might enjoy a unique dining experience. "
            "How about a fusion restaurant that mixes different cuisines, like an Asian-Latin "
            "fusion spot? They often have creative and exciting dishes that can be quite the "
            "adventure for a foodie. If you're interested, I can help you find a specific place "
            "based on your location!"
        )

    # General dinner recommendation
    if (
        "dinner tonight" in question_lower
        or "pick a restaurant" in question_lower
        or "heading out for dinner" in question_lower
    ):
        if has_allergy:
            return (
                "Considering your severe peanut allergy, it's important to choose a restaurant "
                "that can accommodate your need for peanut-free, allergy-safe options. Here are "
                "a few suggestions you might consider:\n\n"
                "1. **Italian Restaurants** - They often have a wide range of dishes that don't "
                "include peanuts. Just ensure to check with the staff about cross-contamination.\n\n"
                "2. **Steakhouses** - These typically focus on meat, vegetables, and potatoes, "
                "which can be a safe choice. Always inform them of your allergy to ensure your "
                "meal is safely prepared.\n\n"
                "3. **Farm-to-Table Restaurants** - These often have knowledgeable staff and "
                "chefs that cater to specific dietary needs and allergies, including peanut "
                "allergies.\n\n"
                "It's always a good idea to call ahead and confirm their ability to accommodate "
                "your allergy requirements. Let me know if you need more specific recommendations "
                "or help with another type of cuisine!"
            )
        return (
            "I'd be happy to help you pick a restaurant! Do you have any cuisine preferences "
            "or dietary restrictions I should keep in mind?"
        )

    # Mike: "What do you know about my food preferences?"
    if "food preferences" in question_lower or "what do you know about" in question_lower:
        if has_memories:
            return (
                "I remember that you're a foodie and open to trying any type of food. "
                "Is there anything new you'd like to add or update about your food preferences?"
            )
        return (
            "I don't have any specific memories about your food preferences yet. "
            "Feel free to tell me more about yourself!"
        )

    # Mike: dietary restrictions / allergy isolation check
    if "food allergies" in question_lower or "dietary restrictions" in question_lower:
        return (
            "Since you haven't mentioned any specific food allergies or dietary restrictions "
            "in our past conversations, I assume there are none. However, if there's anything "
            "new you want to share or if you're dining with someone who has specific needs, "
            "just let me know!"
        )

    # Fallback
    if not has_memories:
        return "I don't have any relevant memories to share right now. If you'd like me to remember something, just tell me!"
    lines = [
        l.strip().lstrip("- ").strip()
        for l in tool_content.replace("Retrieved memories:", "").split("\n")
        if l.strip()
    ]
    if lines:
        return "Based on what I remember: " + "; ".join(lines[:3]) + "."
    return "I've recalled what I had stored. Is there anything specific you'd like to know?"


class MockMemoryLLM(BaseChatModel):
    """Rule-based LLM that triggers save/retrieve memory tools for lab demos."""

    save_tool_name: str = "save_memory"
    search_tool_name: str = "retrieve_memories"
    use_manage_memory_schema: bool = False

    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[CallbackManagerForLLMRun] = None,
        **kwargs: Any,
    ) -> ChatResult:
        if not messages:
            return ChatResult(
                generations=[ChatGeneration(message=AIMessage(content="I'm here. How can I help?"))]
            )

        last = messages[-1]

        # Last message is a tool result — generate natural reply (visible to user)
        if isinstance(last, ToolMessage):
            time.sleep(random.uniform(0.4, 0.9))
            tool_content = _get_content(last)
            user_message = _last_user_message(messages)
            if "memory saved" in tool_content.lower() or (
                "saved" in tool_content.lower() and "memory" in tool_content.lower()
            ):
                saved_content = tool_content
                if "memory saved:" in tool_content.lower():
                    saved_content = tool_content.split(":", 1)[-1].strip()
                reply = _reply_after_save(saved_content, user_message, messages)
            elif "retrieved memories" in tool_content.lower() or "no relevant" in tool_content.lower():
                reply = _reply_after_retrieve(tool_content, user_message, messages)
            else:
                reply = "Done. " + tool_content[:200]
            return ChatResult(
                generations=[ChatGeneration(message=AIMessage(content=reply))]
            )

        # Last message is from the user — decide: retrieve, save, or acknowledge
        # Small delay for the internal tool-call decision step
        if isinstance(last, HumanMessage):
            time.sleep(0.1)
            content = _get_content(last)
            call_id = f"call_{uuid.uuid4().hex[:12]}"

            # Check recall first so retrieval queries aren't misread as facts to save
            if _looks_like_recall(content):
                query = content[:100] if len(content) >= 20 else "user information"
                tool_call = ToolCall(
                    id=call_id,
                    name=self.search_tool_name,
                    args={"query": query},
                )
                return ChatResult(
                    generations=[
                        ChatGeneration(message=AIMessage(content="", tool_calls=[tool_call]))
                    ]
                )

            if _looks_like_remember_this(content):
                if self.use_manage_memory_schema:
                    tool_call = ToolCall(
                        id=call_id,
                        name=self.save_tool_name,
                        args={"content": content, "action": "create"},
                    )
                else:
                    tool_call = ToolCall(
                        id=call_id,
                        name=self.save_tool_name,
                        args={"content": content},
                    )
                return ChatResult(
                    generations=[
                        ChatGeneration(message=AIMessage(content="", tool_calls=[tool_call]))
                    ]
                )

            # Default: brief acknowledgment
            return ChatResult(
                generations=[
                    ChatGeneration(
                        message=AIMessage(content="Thanks for sharing. I'll keep that in mind.")
                    )
                ]
            )

        # Fallback
        return ChatResult(
            generations=[ChatGeneration(message=AIMessage(content="I'm not sure how to respond to that."))]
        )

    @property
    def _llm_type(self) -> str:
        return "mock_memory_llm"

    def bind_tools(
        self,
        tools: Sequence[Any],
        *,
        tool_choice: Optional[str] = None,
        **kwargs: Any,
    ) -> "MockMemoryLLM":
        """Return self; this implementation already emits tool_calls, no binding needed."""
        return self
