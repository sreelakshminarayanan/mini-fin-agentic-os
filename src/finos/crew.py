from crewai import Agent, Crew, LLM, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
from finos.models import InitialNewsResearchOutput, NewsResearchOutput
from finos.tools.html_richer import HtmlRicherTool
from finos.tools.custom_tool import YahooFinanceEntityInfoTool
from finos.tools.news_api_tool import NewsApiTool
# If you want to run a snippet of code before or after the crew starts,
# you can use the @before_kickoff and @after_kickoff decorators
# https://docs.crewai.com/concepts/crews#example-crew-class-with-decorators

@CrewBase
class Finos():
    """Finos crew"""

    agents: list[BaseAgent]
    tasks: list[Task]
    news_tool = NewsApiTool()
    yahoo_finance_tool = YahooFinanceEntityInfoTool()
    html_richer_tool = HtmlRicherTool()
    llm = LLM(model="gpt-4.1-mini")

    # Learn more about YAML configuration files here:
    # Agents: https://docs.crewai.com/concepts/agents#yaml-configuration-recommended
    # Tasks: https://docs.crewai.com/concepts/tasks#yaml-configuration-recommended
    
    # If you would like to add tools to your agents, you can learn more about it here:
    # https://docs.crewai.com/concepts/agents#agent-tools
    @agent
    def researcher(self) -> Agent:
        return Agent(
            config=self.agents_config['researcher'], # type: ignore[index]
            tools=[self.news_tool],
            llm=self.llm,
            verbose=True
        )

    @agent
    def entity_finance_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config['entity_finance_analyst'], # type: ignore[index]
            tools=[self.yahoo_finance_tool],
            llm=self.llm,
            verbose=True
        )

    @agent
    def html_generator(self) -> Agent:
        return Agent(
            config=self.agents_config['html_generator'], # type: ignore[index]
            tools=[self.html_richer_tool],
            llm=self.llm,
            verbose=True
        )

    # To learn more about structured task outputs,
    # task dependencies, and task callbacks, check out the documentation:
    # https://docs.crewai.com/concepts/tasks#overview-of-a-task
    @task
    def research_task(self) -> Task:
        return Task(
            config=self.tasks_config['research_task'], # type: ignore[index]
            output_json=InitialNewsResearchOutput,
        )

    @task
    def entity_enrichment_task(self) -> Task:
        return Task(
            config=self.tasks_config['entity_enrichment_task'], # type: ignore[index]
            context=[self.research_task()],
            output_json=NewsResearchOutput,
        )

    @task
    def html_generation_task(self) -> Task:
        return Task(
            config=self.tasks_config['html_generation_task'], # type: ignore[index]
            context=[self.entity_enrichment_task()],
        )

    @crew
    def crew(self) -> Crew:
        """Creates the Finos crew"""
        # To learn how to add knowledge sources to your crew, check out the documentation:
        # https://docs.crewai.com/concepts/knowledge#what-is-knowledge

        return Crew(
            agents=[
                self.researcher(),
                self.entity_finance_analyst(),
                self.html_generator(),
            ],
            tasks=[
                self.research_task(),
                self.entity_enrichment_task(),
                self.html_generation_task(),
            ],
            process=Process.sequential,
            verbose=True,
            # process=Process.hierarchical, # In case you wanna use that instead https://docs.crewai.com/how-to/Hierarchical/
        )
