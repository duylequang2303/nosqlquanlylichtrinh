package vn.duy.nosqlschedule.domain.neo4j;

import lombok.Data;
import org.springframework.data.neo4j.core.schema.Id;
import org.springframework.data.neo4j.core.schema.Node;

@Data
@Node("Event")
public class EventNode {
    @Id
    private String id;
    private String title;
    private String startAt;
}
